# ROS 2 인터페이스

정의는 [repair_interfaces](../repair_interfaces/README.md), ROS 이름은 `repair_common/repair_common/names.py`에서 관리한다. `robotN`은 `robots.yaml`에 있는 `robot1`~`robot4`다.

| 이름 | 타입 | 호출자 → 서버 / 입력 → 출력 |
|---|---|---|
| `/work/request` | WorkRequest | GUI·웹·CLI → 관제 / 품목 배열, 작업장, 품목 순서의 지정 로봇 → 수락, 작업 ID, 메시지 |
| `/work/done` | WorkDone | GUI·웹·CLI → 관제 / 작업 ID → 수락, 메시지 |
| `/work/cancel` | TaskCancel | GUI·웹·CLI → 관제 / 작업 ID → 수락, 메시지 |
| `/robot/summon` | Summon | GUI·웹·CLI → 관제 / 로봇 ID, 장소 이름 → 수락, 메시지 |
| `/inventory/adjust` | InventoryAdjust | GUI·웹·CLI → 관제 / 품목, 증감량 → 수락, 수량, 메시지 |
| `/control/estop` | std_srvs/SetBool | GUI·웹·CLI → 관제 / 정지 설정 → 결과, 메시지 |
| `/control/status` | SystemStatus | 관제 → GUI·웹·CLI / 로봇, 작업, 장소, 재고, 이벤트 및 정지 상태 |
| `/robotN/move_to` | MoveTo | 관제 → 주행 / map 기준 x·y(m), yaw(rad) → success |
| `/robotN/pick_place` | PickPlace | 관제 → 팔 / PICK=0(품목, PoseStamped), PLACE=1(품목, preset) → success |
| `/vision/detect` | Detect | 관제 → 비전 / 로봇 ID, 품목 → success, `robotN/base_link` 기준 PoseStamped |
| `/robotN/amcl_pose` | PoseWithCovarianceStamped | 주행 → 관제 상태판 |
| `/<장비>/equipment_task` | EquipmentTask | 독립 테스트 클라이언트 → fake 서버 / operation, target → success, message 및 phase 피드백 |

WorkRequest의 작업장이 비어 있으면 첫 번째 작업장을 선택한다. 로봇 지정이 비어 있으면 자동 배정한다. Nav2에는 로봇별 `navigate_to_pose`를 사용한다. 장비 namespace와 명령은 [장비 문서](EQUIPMENT.md)를 참고한다.

## Isaac 표준 브리지 계약

| 방향 | namespace 내부 이름 | 메시지 |
|---|---|---|
| 구동 → Isaac | `cmd_vel`, `joint_command` | Twist, JointState |
| Isaac → ROS | `scan`, `odom`, `joint_states` | LaserScan, Odometry, JointState |
| Isaac → ROS | `wrist_cam/rgb`, `wrist_cam/depth`, `wrist_cam/camera_info` | Image, Image, CameraInfo |
| Isaac → ROS | TF | TFMessage · namespace 또는 frame prefix 규칙 협의 필요 |

Isaac의 그래프 생성은 TODO다. 커스텀 타입을 바꾸면 은정 리뷰 후 세 PC에서 같은 커밋을 빌드하고, fake 및 실제 연결에서 필드를 확인한다.
