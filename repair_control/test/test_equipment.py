"""장비 수동 조작 — 명령 검사 · 안전 규칙 · 상태 기억 · 정지 · 비상정지 (ROS 없이)."""
import threading

from fakes import _Log, wait_until
from repair_interfaces.msg import EquipmentState

from repair_common.config_loader import load_equipment
from repair_control.equipment import EquipmentManager


class FakeClient:
    """장비 액션 서버 흉내. hold=True 면 release() 전까지 실행 중으로 남는다."""

    def __init__(self, ok=True, hold=False, online=True):
        self.ok, self.online = ok, online
        self.gate = threading.Event()
        if not hold:
            self.gate.set()
        self.calls = []
        self.cancelled = False

    def ready(self):
        return self.online

    def cancel(self):
        self.cancelled = True
        self.gate.set()

    def release(self):
        self.gate.set()

    def send(self, op, target, on_phase):
        self.calls.append((op, target))
        on_phase('RUNNING')
        self.gate.wait(5)
        if self.cancelled:
            return False, 'CANCELED'
        return self.ok, 'ok' if self.ok else 'fail'


class Node:
    def __init__(self):
        self.estop = False
        self.events = _Log()


def make(**clients):
    node = Node()
    made = {}

    def factory(eid):
        made[eid] = clients.get(eid) or FakeClient()
        return made[eid]
    return EquipmentManager(node, load_equipment(), factory), made, node


def idle(m, eid):
    return lambda: m.items[eid].state == EquipmentState.IDLE


def test_config_has_two_lifts_forklift_vehicle():
    m, _, _ = make()
    assert set(m.items) == {'lift_1', 'lift_2', 'forklift', 'vehicle'}
    assert [s.equipment_id for s in m.to_msgs()] == list(m.items)


def test_lift_raise_lower_updates_position():
    m, c, _ = make()
    ok, _ = m.command('lift_1', 'raise')
    assert ok and wait_until(idle(m, 'lift_1'))
    assert m.items['lift_1'].position == 'raised' and c['lift_1'].calls == [('raise', '')]
    assert m.command('lift_1', 'lower')[0] and wait_until(idle(m, 'lift_1'))
    assert m.items['lift_1'].position == 'lowered'
    assert m.items['lift_2'].position == 'lowered'                       # 리프트 2 는 따로


def test_bad_names_and_targets_are_rejected():
    m, _, _ = make()
    assert not m.command('lift_3', 'raise')[0]
    assert not m.command('lift_1', 'fly')[0]
    assert not m.command('forklift', 'goto', 'moon')[0]
    assert not m.command('vehicle', 'enter', '')[0]


def test_vehicle_starts_where_config_says():
    m, _, _ = make()
    assert m.items['vehicle'].position == load_equipment()['equipment']['vehicle'].get('start', 'outside')


def test_vehicle_needs_lowered_lift_and_tracks_position():
    m, _, _ = make()
    m.items['vehicle'].position = 'outside'
    assert m.command('lift_1', 'raise')[0] and wait_until(idle(m, 'lift_1'))
    ok, msg = m.command('vehicle', 'enter', 'lift_1')
    assert not ok and '내려가 있지 않음' in msg                            # 올라간 리프트로는 입고 불가
    assert m.command('lift_1', 'lower')[0] and wait_until(idle(m, 'lift_1'))
    assert m.command('vehicle', 'enter', 'lift_1')[0] and wait_until(idle(m, 'vehicle'))
    assert m.items['vehicle'].position == 'lift_1'
    assert not m.command('vehicle', 'enter', 'lift_2')[0]                 # 이미 들어와 있음
    assert not m.command('vehicle', 'exit', 'lift_2')[0]                  # 거기 없음
    assert m.command('vehicle', 'exit', 'lift_1')[0] and wait_until(idle(m, 'vehicle'))
    assert m.items['vehicle'].position == 'outside'


def test_lift_cannot_move_while_vehicle_drives_in():
    car = FakeClient(hold=True)
    m, _, _ = make(vehicle=car)
    m.items['vehicle'].position = 'outside'
    assert m.command('vehicle', 'enter', 'lift_1')[0]
    assert wait_until(lambda: car.calls)
    ok, msg = m.command('lift_1', 'raise')
    assert not ok and '드나드는 중' in msg
    assert m.command('lift_2', 'raise')[0]                                # 다른 리프트는 됨
    car.release()
    assert wait_until(idle(m, 'vehicle'))
    assert m.command('lift_1', 'raise')[0]


def test_forklift_call_pick_place_home():
    m, c, _ = make()
    assert not m.command('forklift', 'place', 'handoff')[0]               # 빈손으로 내려놓기 불가
    for op, tgt in (('goto', 'tire_rack'), ('pick', 'tire_rack'), ('goto', 'handoff')):
        assert m.command('forklift', op, tgt)[0] and wait_until(idle(m, 'forklift'))
    f = m.items['forklift']
    assert f.holding and f.position == 'handoff'
    assert not m.command('forklift', 'pick', 'handoff')[0]                # 들고 또 꺼내기 불가
    assert m.command('forklift', 'place', 'handoff')[0] and wait_until(idle(m, 'forklift'))
    assert m.command('forklift', 'home')[0] and wait_until(idle(m, 'forklift'))
    assert not f.holding and f.position == 'forklift_home'


def test_one_command_at_a_time_and_stop():
    lift = FakeClient(hold=True)
    m, _, _ = make(lift_1=lift)
    assert m.command('lift_1', 'raise')[0]
    assert not m.command('lift_1', 'lower')[0]                            # 실행 중
    assert m.command('lift_1', 'stop')[0] and lift.cancelled
    assert wait_until(lambda: m.items['lift_1'].state == EquipmentState.FAILED)
    assert m.items['lift_1'].position == 'unknown'                        # 중간에 멈춤 → 확인 필요
    assert not m.command('vehicle', 'enter', 'lift_1')[0]                 # 확인 전엔 입고 불가


def test_estop_cancels_and_blocks():
    lift = FakeClient(hold=True)
    m, _, node = make(lift_1=lift)
    assert m.command('lift_1', 'raise')[0]
    node.estop = True
    m.estop()
    assert lift.cancelled
    assert not m.command('lift_2', 'raise')[0]


def test_offline_server():
    m, _, _ = make(forklift=FakeClient(online=False))
    ok, msg = m.command('forklift', 'home')
    assert not ok and '서버 없음' in msg
    assert m.to_msgs()[2].state == EquipmentState.OFFLINE


def test_results_go_to_db(tmp_path):
    from repair_database.db import RepairDB
    m, _, node = make(lift_2=FakeClient(ok=False))
    node.db = RepairDB(str(tmp_path / 'r.db'))
    assert m.command('lift_1', 'raise')[0] and wait_until(idle(m, 'lift_1'))
    assert m.command('lift_2', 'raise')[0]
    assert wait_until(lambda: m.items['lift_2'].state == EquipmentState.FAILED)
    rows = node.db._all('SELECT equipment_id, operation, result FROM equipment_log ORDER BY id')
    assert rows == [{'equipment_id': 'lift_1', 'operation': 'raise', 'result': 'SUCCESS'},
                    {'equipment_id': 'lift_2', 'operation': 'raise', 'result': 'FAILED'}]
    node.db.close()
