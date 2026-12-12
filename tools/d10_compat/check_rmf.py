"""Drive the baseline RMF/Fake harness with extra boundary observations."""
import json
import time

import verify_live
from repair_common.config_loader import load_equipment, load_locations
from repair_control.events import EventLog
from repair_control.reservations import Reservations
from repair_control.task_manager import TaskManager
from repair_database.db import RepairDB
from repair_control.fake_equipment_executor import FakeEquipmentExecutor


def record(case, **observed):
    row = dict(case=case, **observed)
    print(json.dumps(row))
    with open('boundary_observations.jsonl', 'a') as output:
        output.write(json.dumps(row) + '\n')


class BoundaryProbe(FakeEquipmentExecutor):
    """Change test inputs at the real callback; run the inherited behavior."""

    def deliver(self, booking, category, description, execution, *, robot_id=''):
        if self.node.db.path == 'complete.db':
            for wrong in ('', 'unrelated-booking'):
                assert not super().deliver(wrong, category, description, execution, robot_id=robot_id)
            assert not self.node.db.equipment_locks()
            assert self.clients['forklift'].starts == 0
            record('invalid_booking', booking=booking, rejected=['empty', 'unrelated'], starts=0)
        return super().deliver(booking, category, description, execution, robot_id=robot_id)

    def tick(self):
        super().tick()
        if self.node.db.path != 'offline_during_run.db' or self.task.step != 'IN_PROGRESS':
            return
        client = self.clients['forklift']
        if client.ready():
            with self.manager.lock:
                assert self.node.db.equipment_locks()
                assert self.node.reservations.zone_snapshot() == {'forklift_area': 'forklift'}
                client.outcome = 'offline'
                assert not client.ready()
                record('offline_during_run', booking=self.booking, executor_ready=False,
                       observed_route_lock='held', classification='no_inflight_offline_contract')


def verify_foreign_robot(node, io, robots, actions, spin):
    locs = load_locations()
    node.db = RepairDB('foreign_robot.db')
    node.tasks = TaskManager(locs)
    node.events = EventLog(node.get_logger(), node.db)
    node.reservations = Reservations(locs['zones'])
    io._reservations = node.reservations
    executor = FakeEquipmentExecutor(node, io, load_equipment(), delay=.30)
    task = executor.submit(node.tasks.default_workplace, 'forklift', 'home')
    deadline = time.monotonic() + 14
    pending = []
    try:
        while not task.finished():
            assert time.monotonic() < deadline
            spin()
            executor.tick()
            while not actions.empty():
                pending.append(actions.get_nowait())
            if executor.booking and pending:
                assigned, category, description, execution = pending.pop(0)
                foreign = next(robot for robot in robots if robot != assigned)
                booking = robots[assigned][0].more().current_task_id()
                accepted = executor.deliver(booking, category, description, execution, robot_id=foreign)
                record('foreign_robot_delivery', booking=booking, assigned_robot=assigned,
                       supplied_robot=foreign, expected='rejected', accepted=accepted,
                       classification='existing_defect' if accepted else 'rejected')
                assert accepted, 'baseline defect changed; review ownership'
        assert task.step == 'COMPLETE'
        assert executor.clients['forklift'].starts == 1
        row = node.db.tasks()[0]
        assert row['robots'] == foreign and row['state'] == 'SUCCESS'
        assert io.status(executor.booking) == 'completed'
        assert not node.db.write_errors
        record('foreign_robot_terminal', booking=executor.booking, assigned_robot=assigned,
               sqlite_robot=row['robots'], state=row['state'], starts=1, rmf_status='completed')
    finally:
        node.db.close()


def main():
    original_verify = verify_live.verify

    def verify(node, io, robots, actions, spin, scenario):
        if scenario is None:
            verify_foreign_robot(node, io, robots, actions, spin)
        else:
            original_verify(node, io, robots, actions, spin, scenario)

    verify_live.FakeEquipmentExecutor = BoundaryProbe
    verify_live.verify = verify
    verify_live.SCENARIOS += [
        ('offline_during_run', 'success', .80, 'COMPLETE', 'completed', 1, False),
        None,
    ]
    verify_live.main()


if __name__ == '__main__':
    main()
