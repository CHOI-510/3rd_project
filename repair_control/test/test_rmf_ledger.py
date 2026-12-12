"""RMF 요청 원장 연결: 전송 전 기록 · 한 번만 전송 · 재시작(crash window) 뒤 격리와 조건부 해제."""
import pytest
from fakes import FakeNode
from test_rmf_backend import Io

from repair_common.config_loader import load_locations
from repair_control import rmf_backend
from repair_control.move_backend import make_backend
from repair_control.reservations import Reservations
from repair_database.db import RepairDB
from repair_database.request_ledger import RequestLedger


@pytest.fixture(autouse=True)
def fast(monkeypatch):
    for name, value in (('STILL_SEC', 0.02), ('STOP_CONFIRM_SEC', 0.2), ('POLL', 0.005),
                        ('RESPONSE_SEC', 0.05), ('ORPHAN_WAIT_SEC', 0.2)):
        monkeypatch.setattr(rmf_backend, name, value)


class LedgerIo(Io):
    """send(payload, request_id) · booking id = 요청 id (RMF 직접 태스크와 같다)."""

    def __init__(self, locs, outcome='completed', db=None):
        super().__init__(locs, outcome)
        self.replies, self.labels, self.db, self.phase_at_send = True, {}, db, []
        self.dest = self.xy          # 재시작 직후에는 이번 프로세스가 보낸 목적지가 없다

    def send(self, payload, request_id=None):
        if payload['type'] == 'robot_task_request':
            self.phase_at_send += [r['phase'] for r in self.db._all('SELECT phase FROM rmf_requests '
                                                                    'WHERE wire_request_id=?', (request_id,))]
            super().send(payload)
            return request_id
        super().send(payload)

    def response(self, request_id):
        return {'success': True, 'state': {'booking': {'id': request_id}}} if self.replies else None

    def labeled(self, task_id, label):
        return label in self.labels.get(task_id, ())


def control(path, outcome='completed', **io_changes):
    """관제 한 번 기동. 같은 path 로 다시 부르면 재시작이다."""
    db = RepairDB(str(path))
    node = FakeNode(db=db)
    node.reservations = Reservations(load_locations().get('zones'))
    node.reservations.try_acquire('charge_A', 'robot1')
    io = LedgerIo(node.locs, outcome, db)
    vars(io).update(io_changes)
    node.mover = rmf_backend.RmfBackend(node, io=io)
    return node, node.robots['robot1'], io


def rows(node):
    return node.db._all('SELECT * FROM rmf_requests ORDER BY created_at')


def seed(path, phase):
    """지난 실행이 그 지점에서 죽은 상태의 원장."""
    db = RepairDB(str(path))
    ledger = RequestLedger(db)
    ledger.register('k', {'type': 'robot_task_request'}, f'repair:{_domain()}', 'robot1', 'stock')
    if phase != 'new':
        assert ledger.claim('k')
    wire = ledger.get('k')['wire_request_id']
    if phase == 'accepted':
        ledger.acknowledge('k', {'success': True, 'state': {'booking': {'id': wire}}})
    db.close()
    return wire


def _domain():
    import os
    return os.environ.get('ROS_DOMAIN_ID', '0')


def test_row_exists_before_publish_and_is_released_after_arrival(tmp_path):
    node, robot, io = control(tmp_path / 'r.db')
    assert node.mover.go(robot, 'stock')
    assert io.phase_at_send == ['submitting']
    (row,) = rows(node)
    assert row['phase'] == 'terminal' and row['final_status'] == 'completed' and row['released_at']
    assert io.requests()[0]['request']['labels'] == [f'l3-idem-{row["wire_request_id"]}']


def test_no_publish_when_the_ledger_cannot_be_written(tmp_path):
    node, robot, io = control(tmp_path / 'r.db')
    node.db._exec('DROP TABLE rmf_requests')
    assert node.mover.go(robot, 'stock') is False
    assert not io.requests() and not node.reservations.transit


def test_each_logical_move_publishes_once_and_a_claimed_key_cannot_be_claimed_again(tmp_path):
    node, robot, io = control(tmp_path / 'r.db')
    assert node.mover.go(robot, 'stock') and node.mover.go(robot, 'tool_rack')
    assert len(io.requests()) == len(rows(node)) == 2
    assert not node.mover.ledger.claim(rows(node)[0]['request_id'])


def test_crash_before_publish_is_released_without_sending(tmp_path):
    seed(tmp_path / 'r.db', 'new')
    node, robot, io = control(tmp_path / 'r.db')
    assert not node.reservations.transit and rows(node)[0]['final_status'] == 'not_sent' and not io.sent


@pytest.mark.parametrize('phase', ['submitting', 'accepted'])
def test_restart_with_open_request_holds_until_terminal_and_still(tmp_path, phase):
    wire = seed(tmp_path / 'r.db', phase)
    node, robot, io = control(tmp_path / 'r.db', outcome='underway', replies=False)
    assert node.reservations.transit == {'robot1'}
    assert node.reservations.owner['stock'] == 'robot1'
    ok, _ = node.reservations.lock_zones(['lane_lift_1'], 'car_1', [])
    assert not ok
    assert node.mover.go(robot, 'tool_rack') is False and not io.requests()
    assert rows(node)[0]['released_at'] is None
    io.labels[wire], io.states[wire], io.replies = [f'l3-idem-{wire}'], 'canceled', True
    io.outcome = 'completed'
    assert node.mover.go(robot, 'tool_rack')
    assert {'type': 'cancel_task_request', 'task_id': wire} in io.sent
    assert rows(node)[0]['released_at'] and len(io.requests()) == 1


def test_restart_without_any_evidence_stays_quarantined(tmp_path):
    seed(tmp_path / 'r.db', 'submitting')
    for _ in range(2):                       # 두 번 재시작해도 같다
        node, robot, io = control(tmp_path / 'r.db', outcome='underway', replies=False)
        assert node.mover.go(robot, 'stock') is False and not io.requests()
        assert node.reservations.transit == {'robot1'} and rows(node)[0]['released_at'] is None
        node.db.close()


def test_relay_label_recovers_a_lost_response_after_restart(tmp_path):
    wire = seed(tmp_path / 'r.db', 'submitting')
    node, robot, io = control(tmp_path / 'r.db', outcome='underway', replies=False)
    io.labels[wire], io.states[wire] = [f'l3-idem-{wire}'], 'canceled'
    assert node.mover._confirm_stop(robot, node.mover._unconfirmed['robot1'])
    assert not node.reservations.transit and rows(node)[0]['released_at']


def test_fsm_backend_leaves_the_ledger_alone(tmp_path):
    seed(tmp_path / 'r.db', 'submitting')
    db = RepairDB(str(tmp_path / 'r.db'))
    node = FakeNode(db=db)
    node.mover = make_backend('fsm', node)
    assert node.mover.go(node.robots['robot1'], 'stock') and not node.reservations.transit


def test_only_one_robot_is_in_rmf_transit_at_a_time(tmp_path):
    seed(tmp_path / 'r.db', 'submitting')            # robot1 의 정지 미확인
    node, _, io = control(tmp_path / 'r.db', outcome='underway', replies=False)
    assert not node.reservations.start_transit('robot2')
    assert node.reservations.transit == {'robot1'}
    node.reservations.transit.clear()
    assert node.reservations.start_transit('robot2') and node.reservations.start_transit('robot2')
    assert not node.reservations.start_transit('robot1')
