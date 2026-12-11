"""토픽 · 서비스 · 액션 이름과 품목 ID의 유일한 출처.

코드에 문자열을 직접 쓰지 말고 항상 여기서 import 한다.
로봇별 이름(MOVE_TO 등)은 namespace 기준 상대 이름이다.
  - 로봇 namespace 안에서 뜨는 노드: 그대로 사용 (예: 'move_to' → /robot1/move_to)
  - 관제처럼 밖에서 부를 때: ns(robot_id, MOVE_TO) → '/robot1/move_to'
"""

# ── 전역 (관제 ↔ GUI, 관제 ↔ 비전)
SYSTEM_STATUS = '/control/status'        # SystemStatus.msg        관제 → GUI
WORK_REQUEST = '/work/request'           # WorkRequest.srv         GUI → 관제
WORK_DONE = '/work/done'                 # WorkDone.srv            GUI → 관제
TASK_CANCEL = '/work/cancel'             # TaskCancel.srv          GUI → 관제
SUMMON = '/robot/summon'                 # Summon.srv              GUI → 관제
INVENTORY_ADJUST = '/inventory/adjust'   # InventoryAdjust.srv     GUI → 관제
ESTOP = '/control/estop'                 # std_srvs/SetBool        GUI → 관제
DETECT = '/vision/detect'                # Detect.srv              관제 → 비전

# ── 로봇별 (namespace 상대 이름)
MOVE_TO = 'move_to'                      # MoveTo.action           관제 → 주행
PICK_PLACE = 'pick_place'                # PickPlace.action        관제 → 팔
ROBOT_POSE = 'amcl_pose'                 # PoseWithCovarianceStamped  주행 → 관제 (표준)
NAV2_ACTION = 'navigate_to_pose'         # Nav2 표준 (move_to_server 만 사용)

# ── 장비별 (namespace 상대 이름, optional)
EQUIPMENT_TASK = 'equipment_task'        # EquipmentTask.action

# ── Isaac 표준 토픽 (참고 · Isaac 쪽은 이 이름으로 OmniGraph 구성)
ISAAC_CMD_VEL = 'cmd_vel'
ISAAC_SCAN = 'scan'
ISAAC_ODOM = 'odom'
ISAAC_JOINT_STATES = 'joint_states'
ISAAC_JOINT_COMMAND = 'joint_command'
ISAAC_WRIST_RGB = 'wrist_cam/rgb'
ISAAC_WRIST_DEPTH = 'wrist_cam/depth'
ISAAC_WRIST_INFO = 'wrist_cam/camera_info'

# ── 품목 ID
PART_A = 'part_A'
DRIVER = 'driver'
WASTE = 'waste'


def ns(robot_id: str, name: str) -> str:
    """로봇 namespace 를 붙인 절대 이름."""
    return f'/{robot_id}/{name}'


def base_frame(robot_id: str) -> str:
    """Detect 결과 pose 의 frame_id (TF 규칙 확정 후 필요하면 여기만 수정)."""
    return f'{robot_id}/base_link'
