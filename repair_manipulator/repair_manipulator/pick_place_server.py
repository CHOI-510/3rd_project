"""실제 팔 서버 (PC A · 지환). 로봇 namespace 안에서 뜬다 → /robotN/pick_place

Isaac 스크립트 안이 아니라 ROS 노드다. IK 를 계산해서 /robotN/joint_command 를 발행하면
Isaac 의 articulation controller 그래프가 받아서 팔을 움직인다.

PICK : goal.pose (robotN/base_link 기준) → pre-grasp(위 10cm) → 접근 → 그리퍼 닫기 → lift
PLACE: config/presets.yaml 의 goal.preset 관절각 → 그리퍼 열기 → 후퇴

TODO(지환)
- IK 방식 결정 (MoveIt2 / 파이썬 IK 라이브러리)
- joint_command(JointState) 발행 · joint_states 로 도달 확인
- 파지 성공 판정 (그리퍼 관절 위치 or 물체 높이)
"""
import os

import rclpy
import yaml
from ament_index_python.packages import get_package_share_directory
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from repair_interfaces.action import PickPlace

from repair_common import names


class PickPlaceServer(Node):
    def __init__(self):
        super().__init__('pick_place_server')
        path = os.path.join(get_package_share_directory('repair_manipulator'), 'config', 'presets.yaml')
        with open(path, encoding='utf-8') as f:
            self.presets = yaml.safe_load(f)['presets']
        self._server = ActionServer(
            self, PickPlace, names.PICK_PLACE, execute_callback=self._execute,
            goal_callback=lambda _: GoalResponse.ACCEPT,
            cancel_callback=lambda _: CancelResponse.ACCEPT,
            callback_group=ReentrantCallbackGroup())

    def _execute(self, gh):
        g = gh.request
        res = PickPlace.Result()
        if g.mode == PickPlace.Goal.PICK:
            ok = self.pick(g.item, g.pose)
        else:
            ok = self.place(g.item, self.presets.get(g.preset))
        if ok:
            gh.succeed()
            res.success = True
        else:
            gh.abort()
        return res

    def pick(self, item, pose) -> bool:
        self.get_logger().warn(f'TODO pick {item}')
        return False

    def place(self, item, joints) -> bool:
        self.get_logger().warn(f'TODO place {item} {joints}')
        return False


def main():
    rclpy.init()
    node = PickPlaceServer()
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
