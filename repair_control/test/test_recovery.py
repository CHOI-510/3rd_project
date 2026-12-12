"""1차 관제 할 일 ① 재시작 시 미완료 작업 정리 · ② 재시도 간격 · ④ 배터리 기준선 알림 (ROS 없이)."""
import time
import types

from fakes import FakeNode, wait_until
from repair_interfaces.msg import RobotState, TaskState
from test_scenario import FINAL, start

from repair_control.battery_model import BatteryModel
from repair_database.db import RepairDB


def _task(tid, wp='lift_1'):
    return types.SimpleNamespace(id=tid, workplace=wp, items=['driver'], robot_ids=['robot1'])


def test_restart_closes_orphan_tasks_and_keeps_finished(tmp_path):
    path = str(tmp_path / 'r.db')
    db = RepairDB(path)
    db.task_created(_task('T001'), 1)                                # 관제가 꺼질 때 진행 중
    db.task_created(_task('T002'), 2)
    db.task_finished(_task('T002'), 'SUCCESS', '완료')
    db.close()
    db = RepairDB(path)                                              # 재시작
    assert db.abort_unfinished() == ['T001']
    rows = {r['task_id']: r for r in db.tasks()}
    assert rows['T001']['state'] == 'CANCELED' and rows['T001']['finished_at'] and '재시작' in rows['T001']['note']
    assert rows['T002']['state'] == 'SUCCESS'
    assert db.stats()['canceled'] == 1 and db.stats()['success'] == 1  # 통계에 들어옴
    assert db.abort_unfinished() == []                                # 두 번째는 할 것 없음
    assert db.next_task_seq() == 3                                    # 번호는 이어서


def test_pick_retry_waits_between_attempts():
    n = FakeNode(detect_fail={'driver'})
    n.pick_retry_sec = 0.2                                            # 1회차 0.2 s · 2회차 0.4 s
    t0 = time.monotonic()
    task, _ = start(n, ['driver'])
    assert wait_until(lambda: task.state in FINAL, timeout=10)
    assert task.state == TaskState.FAILED and time.monotonic() - t0 >= 0.6
    lines = [line for line in n.get_logger().lines if '재시도' in line]
    assert len(lines) == 2 and '인식 실패' in lines[0] and '재인식' in lines[0]


def test_cancel_during_retry_wait_is_immediate():
    n = FakeNode(detect_fail={'driver'})
    n.pick_retry_sec = 30.0
    task, _ = start(n, ['driver'])
    assert wait_until(lambda: any('재시도' in line for line in n.get_logger().lines), timeout=5)
    t0 = time.monotonic()
    task.cancel_event.set()
    assert wait_until(lambda: task.state in FINAL, timeout=5)
    assert time.monotonic() - t0 < 3.0                                # 30 s 를 다 기다리지 않음


def test_battery_low_and_recovered_events_once():
    m = BatteryModel({'assign_min': 40.0, 'drain_moving': 1.0, 'drain_working': 0.0, 'charge_rate': 1.0})
    r = types.SimpleNamespace(id='robot1', state=RobotState.MOVING, battery=41.5, location='x', home='charge_A')
    assert m.update([r], 1.0) == []                                   # 첫 호출: 기준만 잡음 (40.5)
    assert [k for _, k in m.update([r], 1.0)] == ['low']              # 39.5
    assert m.update([r], 1.0) == []                                   # 계속 낮아도 1번만
    r.state, r.location = RobotState.CHARGING, 'charge_A'
    assert m.update([r], 4.0) == []                                   # 42.5 · 아직 기준 + 5 미만
    assert [k for _, k in m.update([r], 3.0)] == ['ok']               # 45.5


def test_low_start_robot_is_not_announced():
    m = BatteryModel({'assign_min': 40.0})
    r = types.SimpleNamespace(id='robot4', state=RobotState.CHARGING, battery=35.0, location='charge_D', home='charge_D')
    assert m.update([r], 0.5) == []
