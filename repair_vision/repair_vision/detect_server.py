"""실제 비전 서버 (PC C · 지환) → /vision/detect · 로봇 4대 공용 1개

스냅샷 방식: 요청이 올 때만 해당 로봇 손목 카메라에서 RGB · depth · camera_info 한 세트를 받는다.
  1. /robotN/wrist_cam/{rgb, depth, camera_info} 를 message_filters 로 묶어 1세트 수신
  2. YOLO 로 req.item 검출 → bbox 중심 픽셀
  3. depth + 내부 파라미터 → 카메라 좌표 3D 점
  4. TF 로 robotN/base_link 기준 변환 → PoseStamped 반환

TODO(지환)
- models/best.pt 로드 (YOLO 모델은 한 번만 올린다)
- 스냅샷 구독 · 해제 방식 (요청 시 구독 → 1세트 받으면 해제)
- TF 규칙 확정 후 tf 구독 방식 맞추기 (/robotN/tf remap vs frame prefix)
"""
import rclpy
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from repair_interfaces.srv import Detect

from repair_common import names


class DetectServer(Node):
    def __init__(self):
        super().__init__('detect_server')
        self.create_service(Detect, names.DETECT, self._on_detect, callback_group=ReentrantCallbackGroup())

    def _on_detect(self, req, res):
        self.get_logger().warn(f'TODO detect {req.robot_id} {req.item}')
        res.success = False
        return res


def main():
    rclpy.init()
    node = DetectServer()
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
