"""Characterize the current WorkRequest boundary without dispatching motion."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from types import SimpleNamespace

import pytest

from fakes import FakeNode
from repair_control import control_node
from repair_database.db import RepairDB
from repair_database.request_ledger import RequestLedger
from repair_interfaces.msg import ItemRequest, TaskState
from repair_interfaces.srv import WorkRequest


class Controller(FakeNode):
    _validate = control_node.ControlNode._validate
    admit = control_node.ControlNode.on_work_request

    def __init__(self, db):
        super().__init__(db=db)
        self.equipment = SimpleNamespace(bay_vehicle=lambda _: True)
        self.starts = []


@pytest.fixture
def controller(tmp_path, monkeypatch):
    connections = []

    def create(restart=False):
        db = RepairDB(str(tmp_path / 'audit.db'))
        connections.append(db)
        if restart:
            db.abort_unfinished()
        return Controller(db)

    def capture_runner(node, task, robots):
        return SimpleNamespace(start=lambda: node.starts.append(task.id))

    monkeypatch.setattr(control_node, 'ScenarioRunner', capture_runner)
    yield create
    for db in connections:
        db.close()


def request(node, workplace='lift_1', item='part_A'):
    msg = WorkRequest.Request(items=[ItemRequest(item=item, count=1)], workplace=workplace)
    return node.admit(msg, WorkRequest.Response())


def simultaneously(call):
    barrier = Barrier(2, timeout=5)

    def run(index):
        barrier.wait()
        return call(index)

    with ThreadPoolExecutor(max_workers=2) as executor:
        return list(executor.map(run, range(2)))


def test_wire_contract_has_no_client_request_identity():
    assert set(WorkRequest.Request.get_fields_and_field_types()) == {'items', 'workplace', 'robot_ids'}
    assert set(WorkRequest.Response.get_fields_and_field_types()) == {'accepted', 'task_id', 'message'}


def test_same_body_while_open_is_rejected_by_workplace_guard(controller):
    node = controller()
    first, retry = request(node), request(node)
    assert first.accepted and not retry.accepted and retry.task_id == ''
    assert first.task_id in retry.message
    assert node.starts == [first.task_id]
    assert len(node.db.tasks()) == 1


def test_concurrent_same_body_in_one_controller_starts_once(controller):
    node = controller()
    replies = simultaneously(lambda _: request(node))
    assert sum(reply.accepted for reply in replies) == 1
    assert len(node.starts) == len(node.db.tasks()) == 1


@pytest.mark.parametrize('terminal', ['SUCCESS', 'CANCELED', 'FAILED'])
def test_same_body_after_terminal_is_admitted_as_new_work(controller, terminal):
    node = controller()
    first = request(node)
    assert first.accepted
    task = node.tasks.get(first.task_id)
    task.state = getattr(TaskState, terminal)
    node.db.task_finished(task, terminal)
    for robot in node.robots.values():
        robot.task_id = ''
    retry = request(node)
    assert retry.accepted and retry.task_id != first.task_id
    assert node.starts == [first.task_id, retry.task_id]
    assert {row['task_id']: row['state'] for row in node.db.tasks()} == {
        first.task_id: terminal, retry.task_id: 'WORKING',
    }


def test_different_work_can_be_admitted_at_another_workplace(controller):
    node = controller()
    first, second = request(node), request(node, workplace='lift_2')
    assert first.accepted and second.accepted and first.task_id != second.task_id
    assert node.starts == [first.task_id, second.task_id]


def test_reopened_controller_db_cannot_recognize_work_request_retry(controller):
    initial = controller()
    first = request(initial)
    assert first.accepted
    initial.db.close()
    restarted = controller(restart=True)
    retry = request(restarted)
    assert retry.accepted and retry.task_id != first.task_id
    assert {row['task_id']: row['state'] for row in restarted.db.tasks()} == {
        first.task_id: 'CANCELED', retry.task_id: 'WORKING',
    }
    assert restarted.starts == [retry.task_id]


def test_injected_inventory_write_failure_rolls_back_and_admission_recovers(controller):
    node = controller()
    count = node.inventory.items['part_A']['count']
    node.db._exec("CREATE TRIGGER fail_inventory BEFORE UPDATE ON inventory "
                  "BEGIN SELECT RAISE(ABORT, 'audit inventory failure'); END")
    reply = request(node)
    assert not reply.accepted and 'audit inventory failure' in reply.message
    assert not node.starts and not node.tasks.tasks and not node.db.tasks()
    assert not node.db._all('SELECT * FROM task_items')
    assert not node.db._all('SELECT * FROM task_robots')
    assert node.inventory.items['part_A']['count'] == count
    assert node.db._all("SELECT count FROM inventory WHERE item='part_A'") == [{'count': count}]
    node.db._exec('DROP TRIGGER fail_inventory')
    retry = request(node)
    assert retry.accepted and node.starts == [retry.task_id]
    assert node.inventory.items['part_A']['count'] == count - 1


@pytest.mark.parametrize('terminal', ['completed', 'canceled', 'failed'])
def test_same_internal_move_key_has_one_claim_and_remains_closed_after_reopen(tmp_path, terminal):
    path = str(tmp_path / 'rmf.db')
    payload = {'type': 'robot_task_request'}
    connections = [RepairDB(path), RepairDB(path)]
    ledgers = [RequestLedger(db) for db in connections]
    key = 'T001:robot1:stock:0'
    try:
        def register_and_claim(index):
            ledger = ledgers[index]
            assert ledger.register(key, payload, 'audit', 'robot1', 'stock', 'T001')
            return ledger.claim(key)

        assert sorted(simultaneously(register_and_claim)) == [False, True]
        wire_id = ledgers[0].get(key)['wire_request_id']
        ledgers[0].release(key, terminal)
    finally:
        for db in connections:
            db.close()
    db = RepairDB(path)
    try:
        reopened = RequestLedger(db)
        assert reopened.register(key, payload, 'audit', 'robot1', 'stock', 'T001')
        assert reopened.get(key)['wire_request_id'] == wire_id
        assert reopened.get(key)['final_status'] == terminal
        assert not reopened.claim(key)
    finally:
        db.close()
