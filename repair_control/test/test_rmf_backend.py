"""move_backend:=rmf · PR #19 인터락: 예약 전 요청 없음, 정지 확인 전 예약 해제 없음 (RMF 통신은 가짜)."""
import threading
import time

import pytest
from fakes import FakeNode, wait_until

from repair_common.config_loader import load_locations, location_xyyaw
from repair_control import rmf_backend
from repair_control.move_backend import make_backend
from repair_control.reservations import Reservations


class Io:
    def __init__(self, locs, outcome='completed'):
        self.locs, self.outcome, self.sent, self.active = locs, outcome, [], False
        self.xy = location_xyyaw(locs, 'charge_A')[:2]
        self.states = {}

    def ready(self):
        return True

    def send(self, payload):
        self.sent.append(payload)
        if payload['type'] == 'robot_task_request':
            wp = payload['request']['description']['phases'][0]['activity']['description']['one_of'][0]['waypoint']
            self.dest = location_xyyaw(self.locs, wp)[:2]
        return str(len(self.sent))

    def response(self, request_id):
        return {'success': True, 'state': {'booking': {'id': 't' + request_id}}}

    def status(self, task_id):
        if self.outcome == 'completed':
            self.xy = self.dest
        return self.states.get(task_id, self.outcome)

    def action_active(self, rid):
        return self.active

    def pose(self, rid):
        return self.xy

    def cancel_motion(self, rid):
        pass

    def requests(self):
        return [p for p in self.sent if p['type'] == 'robot_task_request']


@pytest.fixture(autouse=True)
def fast(monkeypatch):
    monkeypatch.setattr(rmf_backend, 'STILL_SEC', 0.02)
    monkeypatch.setattr(rmf_backend, 'STOP_CONFIRM_SEC', 0.2)
    monkeypatch.setattr(rmf_backend, 'POLL', 0.005)


def setup(outcome='completed'):
    node = FakeNode()
    node.reservations = Reservations(load_locations().get('zones'))
    node.reservations.try_acquire('charge_A', 'robot1')
    node.mover = rmf_backend.RmfBackend(node, io=Io(node.locs, outcome))
    return node, node.robots['robot1'], node.mover.io


def test_backend_names():
    for name in ('fsm', 'reservations', 'rmf'):
        assert make_backend(name, FakeNode()).name == name


def test_success_releases_previous_place_after_arrival():
    node, robot, io = setup()
    assert node.mover.go(robot, 'stock')
    assert robot.location == 'stock' and node.reservations.snapshot() == {'stock': 'robot1'}
    assert not node.reservations.transit and len(io.requests()) == 1


def test_no_request_while_destination_is_locked_by_equipment():
    node, robot, io = setup()
    ok, why = node.reservations.lock_zones(['lane_lift_1'], 'car_1', [])
    assert ok, why
    result = {}
    th = threading.Thread(target=lambda: result.update(ok=node.mover.go(robot, 'lift_1_tray')), daemon=True)
    th.start()
    time.sleep(0.1)
    assert io.requests() == []                       # 목적지 잠김 · wait 지점도 잠긴 동안 RMF 요청 없음
    node.reservations.unlock_zones('car_1')
    th.join(3)
    assert result['ok']


def test_equipment_cannot_lock_route_while_rmf_is_moving():
    node, robot, io = setup(outcome='underway')
    th = threading.Thread(target=lambda: node.mover.go(robot, 'stock'), daemon=True)
    th.start()
    assert wait_until(lambda: io.requests())
    ok, why = node.reservations.lock_zones(['lane_lift_1'], 'car_1', [])
    assert not ok and 'robot1' in why
    io.outcome, io.states = 'canceled', {}
    th.join(3)


def test_unconfirmed_stop_keeps_reservations_and_blocks_next_move():
    node, robot, io = setup(outcome='failed')
    io.active = False
    orig = io.send

    def send(payload):
        if payload['type'] == 'cancel_task_request':
            io.active = True                          # 취소 응답 뒤에도 주행 goal 이 살아 있음
        return orig(payload)
    io.send = send
    assert node.mover.go(robot, 'stock') is False
    assert node.reservations.snapshot() == {'charge_A': 'robot1', 'stock': 'robot1'}
    assert node.reservations.transit == {'robot1'}
    assert node.mover.go(robot, 'tool_rack') is False and len(io.requests()) == 1
    io.active = False                                  # 실제로 멈춘 뒤에야 다음 이동
    io.outcome = 'completed'
    io.states = {'t1': 'failed'}
    assert node.mover.go(robot, 'tool_rack') and not node.reservations.transit


def test_cancel_stops_and_raises():
    node, robot, io = setup(outcome='underway')
    stop = threading.Event()

    class Cancel(Exception):
        pass

    def check():
        if stop.is_set():
            io.outcome = 'canceled'
            raise Cancel()
    threading.Timer(0.05, stop.set).start()
    with pytest.raises(Cancel):
        node.mover.go(robot, 'stock', check)
    assert any(p['type'] == 'cancel_task_request' for p in io.sent)
    assert not node.reservations.transit
