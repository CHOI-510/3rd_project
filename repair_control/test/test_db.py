"""DB — 재고 영속화 · 작업 번호 이어가기 · 작업 이력 · 통계 · 알림."""
from fakes import FakeNode, wait_until
from repair_interfaces.msg import TaskState

from repair_common.config_loader import load_inventory
from repair_control.db import RepairDB
from repair_control.events import EventLog
from repair_control.scenario_fsm import ScenarioRunner


def run_cycle(node, items):
    robots = node.allocator.pick(node.robots, len(items))
    task = node.tasks.create(items, 'lift_1', robots)
    node.db.task_created(task, task.seq)
    for i in items:
        node.inventory.take(i)
    for r in robots:
        r.task_id = task.id
    ScenarioRunner(node, task, robots).start()
    assert wait_until(lambda: task.state == TaskState.ASSISTING)
    task.done_event.set()
    assert wait_until(lambda: task.state in (TaskState.SUCCESS, TaskState.FAILED, TaskState.CANCELED))
    return task


def test_inventory_survives_restart(tmp_path):
    path = str(tmp_path / 'repair.db')
    db = RepairDB(path)
    cfg = db.load_inventory(load_inventory())
    assert cfg['inventory']['part_A']['count'] == 5               # 처음엔 yaml 값
    db.save_inventory('part_A', 3)
    db.close()

    db2 = RepairDB(path)                                          # 관제 재시작
    assert db2.load_inventory(load_inventory())['inventory']['part_A']['count'] == 3


def test_task_numbers_continue_after_restart(tmp_path):
    path = str(tmp_path / 'repair.db')
    n = FakeNode(db=RepairDB(path))
    t1 = run_cycle(n, ['part_A'])
    assert t1.id == 'T001'
    n.db.close()

    n2 = FakeNode(db=RepairDB(path))
    t2 = run_cycle(n2, ['part_A'])
    assert t2.id == 'T002'                                        # T001 중복 안 됨


def test_cycle_is_recorded_with_steps_and_stats():
    n = FakeNode(db=RepairDB(':memory:'))
    task = run_cycle(n, ['part_A', 'driver'])
    assert task.state == TaskState.SUCCESS

    row = n.db.tasks()[0]
    assert row['state'] == 'SUCCESS' and row['assisting_at'] and row['finished_at']
    steps = n.db._all('SELECT step, ok FROM task_steps WHERE task_id=?', (task.id,))
    assert len(steps) == 5 * 2 + 6 * 2                            # 운반 5단계 ×2 + 회수 6단계 ×2
    assert all(s['ok'] for s in steps)

    st = n.db.stats()
    assert st['total'] == 1 and st['success'] == 1 and st['success_rate'] == 1.0
    assert n.db.load_inventory(load_inventory())['inventory']['part_A']['count'] == 4


def test_failure_recorded_and_counted():
    n = FakeNode(db=RepairDB(':memory:'), detect_fail={'part_A'})
    robots = n.allocator.pick(n.robots, 1)
    task = n.tasks.create(['part_A'], 'lift_1', robots)
    n.db.task_created(task, task.seq)
    robots[0].task_id = task.id
    ScenarioRunner(n, task, robots).start()
    assert wait_until(lambda: task.state == TaskState.FAILED)
    st = n.db.stats()
    assert st['failed'] == 1 and st['success_rate'] == 0.0
    assert n.db.failed_steps()[0]['step'] == 'part_A 인식 · 집기'


def test_event_log_keeps_recent_and_writes_db():
    class L:
        def __init__(self):
            self.out = []

        def info(self, m):
            self.out.append(m)

        warning = error = info

    db = RepairDB(':memory:')
    log = EventLog(L(), db, keep=3)
    for i in range(5):
        log.warn(f'e{i}', robot_id='robot1')
    assert [e['message'] for e in log.recent] == ['e2', 'e3', 'e4']
    assert len(db.recent_events(10)) == 5
    assert EventLog(L(), db, keep=2).recent[-1]['message'] == 'e4'   # 재시작해도 최근 알림 복원
