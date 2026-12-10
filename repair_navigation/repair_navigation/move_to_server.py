"""실제 주행 서버 (PC A · 우현). 로봇 namespace 안에서 뜬다.

MoveTo(x, y, yaw) → Nav2 navigate_to_pose 로 전달 → 도착 후 정차 보정 → success
관제와 (나중의) RMF fleet adapter 는 Nav2 를 직접 부르지 않고 항상 여기를 거친다.

TODO(우현)
- 정차 보정: amcl_pose 와 목표 yaw 차이를 cmd_vel 로 미세 회전 · 전진
- 실패 · 재시도 정책 (Nav2 recovery 이후에도 실패하면 success=False)
- /robotN/amcl_pose 발행 확인 (관제 상태판이 이걸 구독)
"""
import math
import time

import rclpy
from action_msgs.msg import GoalStatus
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient, ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from repair_interfaces.action import MoveTo

from repair_common import names


def _wait(future, timeout):
    end = time.monotonic() + timeout
    while not future.done():
        if time.monotonic() > end:
            return None
        time.sleep(0.02)
    return future.result()


class MoveToServer(Node):
    def __init__(self):
        super().__init__('move_to_server')
        cb = ReentrantCallbackGroup()
        self.nav = ActionClient(self, NavigateToPose, names.NAV2_ACTION, callback_group=cb)
        self._server = ActionServer(
            self, MoveTo, names.MOVE_TO, execute_callback=self._execute,
            goal_callback=lambda _: GoalResponse.ACCEPT,
            cancel_callback=lambda _: CancelResponse.ACCEPT, callback_group=cb)

    def _execute(self, gh):
        g = gh.request
        res = MoveTo.Result()
        if not self.nav.wait_for_server(timeout_sec=5.0):
            self.get_logger().error('Nav2 navigate_to_pose 없음')
            gh.abort()
            return res

        goal = NavigateToPose.Goal()
        goal.pose.header.frame_id = 'map'
        goal.pose.header.stamp = self.get_clock().now().to_msg()
        goal.pose.pose.position.x = g.x
        goal.pose.pose.position.y = g.y
        goal.pose.pose.orientation.z = math.sin(g.yaw / 2.0)
        goal.pose.pose.orientation.w = math.cos(g.yaw / 2.0)

        nav_gh = _wait(self.nav.send_goal_async(goal), 5.0)
        if nav_gh is None or not nav_gh.accepted:
            gh.abort()
            return res
        fut = nav_gh.get_result_async()
        while not fut.done():
            if gh.is_cancel_requested:
                nav_gh.cancel_goal_async()
                gh.canceled()
                return res
            time.sleep(0.05)
        if fut.result().status != GoalStatus.STATUS_SUCCEEDED:
            gh.abort()
            return res

        # TODO(우현): 정차 보정
        gh.succeed()
        res.success = True
        return res


def main():
    rclpy.init()
    node = MoveToServer()
    ex = MultiThreadedExecutor()
    ex.add_node(node)
    try:
        ex.spin()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
