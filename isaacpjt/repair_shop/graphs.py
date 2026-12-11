"""로봇별 ROS2 Bridge OmniGraph (상엽)

로봇마다 namespace = robot['name'] 으로 아래 표준 토픽만 연결한다.
  발행: scan (LaserScan) · odom · tf · joint_states · wrist_cam/{rgb, depth, camera_info}
  구독: cmd_vel (Twist) · joint_command (JointState)
카메라는 저주기(2~5 Hz) · 640x480 으로 시작 (GPU 부하)

TF 규칙(12/11 확정): /robotN/tf · /robotN/tf_static · 프레임 이름엔 접두사 없음 (README 「결정 사항」)
"""


def build_robot_graph(robot, cfg):
    ns = robot['name']
    # TODO(상엽): og.Controller.edit(...) 로 ROS2Context · ROS2PublishLaserScan · ROS2SubscribeTwist
    #   · ROS2PublishJointState · ROS2SubscribeJointState · ROS2CameraHelper(rgb, depth, camera_info) 구성
    #   각 노드의 nodeNamespace = ns
    print(f'[graphs] {ns} 그래프 생성 (TODO)')
