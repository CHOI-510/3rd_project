"""시나리오 실행기 — 트레이 방식 한 사이클 · 트레이 대기 · 실패 · 취소 · 비상정지."""
import time

from fakes import FakeNode, wait_until
from repair_interfaces.msg import RobotState, TaskState

from repair_control.scenario_fsm import ScenarioRunner

FINAL = (TaskState.SUCCESS, TaskState.FAILED, TaskState.CANCELED)


def start(node, items, requested=None):
    robots = node.allocator.pick(node.robots, len(items), requested)
    task = node.tasks.create(items, 'lift_1', robots)
    for i in items:
        node.inventory.take(i)
    for r in robots:
        r.task_id = task.id
    ScenarioRunner(node, task, robots).start()
    return task, robots


def counts(node):
    return {k: v['count'] for k, v in node.inventory.items.items()}


def all_home(node):
    return all(r.state == RobotState.CHARGING and r.location == r.home and r.task_id == ''
               for r in node.robots.values())


def test_full_cycle_drop_and_go_then_new_robots_collect():
    n = FakeNode()
    task, (r1, r2) = start(n, ['part_A', 'driver'])

    assert wait_until(lambda: task.state == TaskState.ASSISTING)
    assert wait_until(lambda: all_home(n))                        # 두고 바로 복귀 → 정비 중엔 로봇 없음
    assert ('place', 'part_A', 'tray') in r1.log and ('place', 'driver', 'tray') in r2.log

    task.done_event.set()                                         # 작업자 정비 완료 → 회수 배정
    assert wait_until(lambda: task.state == TaskState.SUCCESS)
    logs = r1.log + r2.log
    for step in [('pick', 'waste'), ('move', 'waste'), ('place', 'waste', 'bin'),
                 ('move', 'tool_rack'), ('place', 'driver', 'rack')]:
        assert step in logs
    assert all_home(n)
    assert counts(n) == {'part_A': 4, 'driver': 2, 'wrench': 2}                # 부품 출고 · 드라이버 반납
    assert set(n.reservations.snapshot()) == {r.home for r in n.robots.values()}


def test_busy_tray_makes_robot_wait_at_wait_point():
    n = FakeNode()
    n.reservations.try_acquire('lift_1_tray', 'someone')          # 트레이를 다른 로봇이 쓰는 중
    task, (r1,) = start(n, ['part_A'])
    assert wait_until(lambda: ('move', 'lift_1_wait') in r1.log)
    time.sleep(0.3)
    assert ('move', 'lift_1_tray') not in r1.log and r1.state == RobotState.WAITING
    n.reservations.release_all('someone')
    assert wait_until(lambda: task.state == TaskState.ASSISTING, 3.0)
    assert ('move', 'lift_1_tray') in r1.log


def test_only_one_robot_owns_a_place():
    n = FakeNode()
    assert n.reservations.try_acquire('stock', 'robot1')
    assert not n.reservations.try_acquire('stock', 'robot2')
    n.reservations.release_all('robot1')
    assert n.reservations.try_acquire('stock', 'robot2')


def test_detect_failure_fails_task_and_restores_stock():
    n = FakeNode(detect_fail={'driver'})
    task, (r1, r2) = start(n, ['part_A', 'driver'])
    assert wait_until(lambda: task.state in FINAL)
    assert task.state == TaskState.FAILED
    assert r2.state == RobotState.FAILED                          # 실패한 로봇은 그 자리 (작업자 확인)
    assert r1.state == RobotState.CHARGING                        # 다른 로봇은 자기 일 마치고 복귀
    assert counts(n) == {'part_A': 4, 'driver': 2, 'wrench': 2}                # 못 집은 드라이버는 재고 되돌림
    assert sum('재시도' in line for line in n.get_logger().lines) == 2


def test_cancel_during_delivery_sends_robots_home_and_restores_stock():
    n = FakeNode(move_time=0.5)
    task, robots = start(n, ['part_A', 'driver'])
    time.sleep(0.1)
    task.cancel_event.set()
    for r in robots:
        r.cancel()
    assert wait_until(lambda: task.state in FINAL)
    assert task.state == TaskState.CANCELED
    assert wait_until(lambda: all_home(n), 5.0)
    assert counts(n) == {'part_A': 5, 'driver': 2, 'wrench': 2}


def test_cancel_while_assisting():
    n = FakeNode()
    task, _ = start(n, ['part_A'])
    assert wait_until(lambda: task.state == TaskState.ASSISTING)
    task.cancel_event.set()
    assert wait_until(lambda: task.state == TaskState.CANCELED)


def test_return_waits_for_free_robot():
    n = FakeNode()
    task, _ = start(n, ['part_A'])
    assert wait_until(lambda: task.state == TaskState.ASSISTING)
    assert wait_until(lambda: all_home(n))
    for r in n.robots.values():
        r.task_id = 'OTHER'                                       # 모두 다른 작업 중
    task.done_event.set()
    assert wait_until(lambda: task.state == TaskState.ALLOCATING)
    n.robots['robot3'].task_id = ''
    assert wait_until(lambda: task.state == TaskState.SUCCESS)
    assert ('pick', 'waste') in n.robots['robot3'].log


def test_estop_pauses_and_resumes_same_step():
    n = FakeNode()
    n.estop = True
    task, (r1,) = start(n, ['part_A'])
    time.sleep(0.2)
    assert r1.log == []                                           # 비상정지 중엔 아무것도 안 함
    n.estop = False
    assert wait_until(lambda: task.state == TaskState.ASSISTING)
    task.done_event.set()
    assert wait_until(lambda: task.state == TaskState.SUCCESS)
