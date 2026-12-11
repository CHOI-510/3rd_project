"""Optional fake action endpoint. Never commands physical equipment."""
import threading
import time

import rclpy
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from repair_interfaces.action import EquipmentTask
from repair_common import names

OPERATIONS = {
    'vehicle': {'enter', 'exit'},
    'forklift': {'retrieve', 'return'},
    'vehicle_lift': {'raise', 'lower'},
}


class FakeEquipment(Node):
    def __init__(self):
        super().__init__('fake_equipment_server')
        self.kind = self.get_namespace().strip('/')
        if self.kind not in OPERATIONS:
            raise ValueError(f'Unknown equipment namespace: {self.kind}')
        self.declare_parameter('duration_sec', 2.0)
        self._lock = threading.Lock()
        self._busy = False
        self._server = ActionServer(
            self, EquipmentTask, names.EQUIPMENT_TASK,
            execute_callback=self._execute, goal_callback=self._goal,
            cancel_callback=lambda _: CancelResponse.ACCEPT,
            callback_group=ReentrantCallbackGroup())

    def _goal(self, request):
        with self._lock:
            if self._busy or request.operation not in OPERATIONS[self.kind] or not request.target.strip():
                return GoalResponse.REJECT
            self._busy = True
            return GoalResponse.ACCEPT

    def _execute(self, goal):
        result = EquipmentTask.Result()
        try:
            deadline = time.monotonic() + max(0.0, float(self.get_parameter('duration_sec').value))
            while time.monotonic() < deadline:
                if goal.is_cancel_requested:
                    result.message = 'FAKE_CANCELED'
                    goal.canceled()
                    return result
                feedback = EquipmentTask.Feedback()
                feedback.phase = 'FAKE_RUNNING'
                goal.publish_feedback(feedback)
                time.sleep(0.1)
            if goal.is_cancel_requested:
                result.message = 'FAKE_CANCELED'
                goal.canceled()
                return result
            result.success = True
            result.message = 'FAKE_ONLY: no physical movement'
            goal.succeed()
            return result
        finally:
            with self._lock:
                self._busy = False


def main():
    rclpy.init()
    node = FakeEquipment()
    executor = MultiThreadedExecutor(num_threads=2)
    executor.add_node(node)
    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        executor.shutdown()
        node.destroy_node()
        rclpy.try_shutdown()
