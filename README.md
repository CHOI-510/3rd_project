# 3rd_project · 정비소 어시스턴트 로봇

Isaac Sim 디지털 트윈 정비소에서 모바일 매니퓰레이터 4대가 작업자에게 부품·공구를 가져다주고,
정비가 끝나면 폐부품 회수와 공구 반납까지 하는 다중 로봇 시스템. (ROKEY 10기 B조 2팀 · 협동 3)

## 구조

```text
~/3rd_project_ws/                    # colcon 워크스페이스 (git 아님)
├── build/ install/ log/             # 빌드 결과
└── src/
    └── repair_project/              # ← 이 레포 (GitHub: 3rd_project)
        ├── CONTRIBUTING.md          # 브랜치 · 커밋 · PR 규칙
        ├── docs/MERGE.md            # 통합 날 절차
        ├── .github/                 # PR · 이슈 템플릿, CODEOWNERS
        ├── test.sh                  # ./test.sh [--smoke]
        ├── setup_env.sh             # source setup_env.sh a|b|c [local]
        ├── fastdds_whitelist.xml    # 팀 공용 유선 whitelist (10.10.0.1~5 + 127.0.0.1)
        ├── repair.repos             # 외부 레포 (나중에 repair_rmf → src/ 에 나란히)
        ├── isaacpjt/repair_shop/    # Isaac Sim · isaac_python 3.11 · 상엽 (COLCON_IGNORE)
        ├── repair_interfaces/       # msg · srv · action · 은정
        ├── repair_common/           # names.py · locations / robots / inventory yaml · 은정
        ├── repair_control/          # 관제 + DB(~/.ros/repair.db) · PC B · 은정
        ├── repair_gui/              # 관리자 GUI (PyQt) · PC B · 은정
        ├── repair_web/              # 작업자 웹 (태블릿 여러 대 · rosbridge) · PC B · 은정
        ├── repair_navigation/       # MoveTo → Nav2 · PC A · 우현   (+ fake)
        ├── repair_manipulator/      # PickPlace · PC A · 지환        (+ fake)
        ├── repair_vision/           # Detect · PC C · 지환           (+ fake)
        └── repair_bringup/          # PC별 launch · fake_all
```

## PC 배치

| PC | 실행 | launch |
|---|---|---|
| A · Isaac GPU 노트북 | Isaac Sim, 로봇마다 move_to_server + pick_place_server (+ Nav2) | `pc_a.launch.py` |
| B · 관제 노트북 | control_node(+DB), 관리자 GUI, 작업자 웹(`web:=true`) | `pc_b.launch.py` |
| C · 비전 노트북 | detect_server 1개 (로봇 4대 공용) | `pc_c.launch.py` |

## 빠른 시작 — 노트북 한 대로 전체 흐름 확인 (Isaac 없이)

```bash
mkdir -p ~/3rd_project_ws/src && cd ~/3rd_project_ws/src
git clone https://github.com/<org>/3rd_project.git repair_project   # 폴더 이름은 repair_project 로 통일
sudo apt install python3-pyqt5 python3-vcstool python3-pytest ros-jazzy-rosbridge-suite
source repair_project/setup_env.sh b local                              # 빌드는 ~/3rd_project_ws 에서 됨
ros2 launch repair_bringup fake_all.launch.py
```
GUI 에서 부품A + 드라이버 체크 → 작업 요청 → 로봇 2대가 가져와 **정비구역 트레이에 두고 바로 복귀** →
작업이 "정비 중"이 되면 정비 완료 → 그때 비어 있는 로봇이 트레이에서 폐부품 · 드라이버를 회수 · 반납 → 복귀.

실패 테스트: `ros2 param set /robot1/fake_pick_place_server fail_rate 0.5`

### 화면 두 가지

| | 관리자 GUI (PyQt) | 작업자 웹 (태블릿) |
|---|---|---|
| 실행 | `pc_b.launch.py` (기본) | `pc_b.launch.py web:=true` |
| 접속 | PC B 화면 | 같은 네트워크에서 `http://<PC B IP>:8080` (여러 대 동시) |
| 연결 | 직접 ROS 노드 | rosbridge :9090 (관제 인터페이스만 허용) |

웹 화면만 미리 보기 (ROS 없이): `cd repair_web/web && python3 -m http.server 8080` → `http://localhost:8080/?demo=1`

### DB (SQLite · 관제 PC `~/.ros/repair.db`)

- 고정값(장소 · 로봇 · 품목 · 기준값)은 **yaml**, 바뀌는 값만 **DB**: 재고(재시작해도 유지) · 작업 이력 · 단계별 소요시간 · 알림
- 처음 켜면 `inventory.yaml` 로 재고를 채운다. 초기화하려면 DB 파일을 지우면 된다
- fake 실행은 `/tmp/repair_fake.db` 에 따로 기록 (실제 기록과 안 섞임)
- 발표용 숫자: `ros2 run repair_control db_report` (성공률 · 평균 소요 · 실패 단계 · 최근 작업, `--csv 폴더` 로 내보내기)

### CLI (GUI 없이)

```bash
ros2 run repair_control cli status                    # 로봇 · 작업 · 재고
ros2 run repair_control cli request part_A driver     # 작업 지시 (자동 배정)
ros2 run repair_control cli request part_A --robots robot3   # 로봇 지정
ros2 run repair_control cli done T001                 # 정비 완료
ros2 run repair_control cli cancel T001               # 작업 취소
ros2 run repair_control cli summon robot3 lift_1_wait   # 소환
ros2 run repair_control cli estop on | off
ros2 run repair_control cli stock part_A 3            # 재고 +3
ros2 run repair_control cli smoke                     # 한 사이클 자동 확인
```

## 테스트

```bash
./test.sh            # 단위 테스트 — 관제 로직(배정 · 시나리오 · 실패 · 비상정지) + yaml 일관성. 빌드 전에도 됨
./test.sh --smoke    # + fake 전체를 GUI 없이 띄워 요청 → 정비 완료 → SUCCESS 까지 (source setup_env.sh b local 먼저)
```

- yaml(좌표 · 장소 이름)을 고쳤으면 PR 전에 꼭 `./test.sh`. 장소 이름 오타를 잡아준다.
- 통합 날에는 일부만 fake 로: `pc_a.launch.py fake_manip:=true` (주행만 진짜) · `fake_nav:=true` (팔만 진짜). 절차는 [docs/MERGE.md](docs/MERGE.md)
- fake 통과가 실제 환경 성공을 뜻하지는 않는다. 접점(이름 · 메시지 · 순서)이 맞는지 확인하는 용도.

## 인터페이스

| 이름 | 종류 | 방향 |
|---|---|---|
| `/work/request` | WorkRequest.srv (품목, 작업장, 지정 로봇) | GUI → 관제 |
| `/work/done` | WorkDone.srv | GUI → 관제 |
| `/work/cancel` | TaskCancel.srv | GUI → 관제 |
| `/robot/summon` | Summon.srv | GUI → 관제 |
| `/inventory/adjust` | InventoryAdjust.srv | GUI → 관제 |
| `/control/estop` | std_srvs/SetBool | GUI → 관제 |
| `/control/status` | SystemStatus.msg (로봇 · 작업 · 장소 · 재고) | 관제 → GUI |
| `/robotN/move_to` | MoveTo.action | 관제 → 주행 |
| `/robotN/pick_place` | PickPlace.action | 관제 → 팔 |
| `/vision/detect` | Detect.srv | 관제 → 비전 |
| `/robotN/amcl_pose` | PoseWithCovarianceStamped | 주행 → 관제 |

## 협업 규칙 (요약 · 전체는 [CONTRIBUTING.md](CONTRIBUTING.md))

- 이슈 → 브랜치 `feat-12-move-to-server` → 커밋 `feat(nav): 정차 보정 추가` → `./test.sh` → PR → 리뷰 1명 → 머지
- type: `feat` · `fix` · `docs` · `chore` / main 직접 push 금지
- `repair_interfaces` 변경 PR 은 은정 리뷰 + 머지 후 공지 → 모두 pull · 다시 빌드

## 설계 규칙

1. **이름은 `repair_common/names.py` 에서만.** 토픽 문자열 하드코딩 금지.
2. **기능 노드끼리 직접 통신 금지.** 비전 ↔ 팔도 관제를 거친다.
3. **Isaac 은 표준 메시지만.** `repair_interfaces` 는 isaac_python 에서 import 안 됨.
4. **로봇 = namespace 1단** (`/robot1/...`). `/robot1/arm/...` 처럼 더 쪼개지 않는다.
5. **`repair_interfaces` 수정은 은정이 공지 후 반영.** 세 PC 가 같은 버전이어야 통신된다.
6. **한 장소 = 한 로봇.** 관제가 목적지를 예약하고, 차 있으면 그 장소의 `wait` 지점에서 기다린다 (`reservations.py`).
7. **좌표 · 장소 이름은 `locations.yaml` 하나.** 장소 이름은 나중에 RMF waypoint 이름이 된다.
8. USD · 모델(`.pt`) 은 git 에 올리지 않는다 (LFS 여부 결정 전까지 드라이브 공유).

## 각자 할 일 (fake → 진짜로 교체)

- **상엽**: `isaacpjt/` 환경 · 스폰 · 로봇별 OmniGraph. `locations.yaml` 좌표 채우기
- **우현**: `move_to_server.py` 정차 보정, Nav2 multi-robot launch (`robot.launch.py` TODO), 맵
- **지환**: `pick_place_server.py` (IK → joint_command), `detect_server.py` (스냅샷 RGB-D → YOLO → base_link 좌표)
- **은정**: 관제 시나리오 · GUI 디자인 · 인터페이스 관리

## 금요일에 정할 것

- [ ] TF 규칙: `/robotN/tf` remap vs frame prefix (`robot1/base_link`)
- [ ] IK 방식: MoveIt2 vs 파이썬 IK
- [ ] 인식 재확인 단계(pre-grasp 에서 한 번 더 Detect) 넣을지
- [ ] 에셋 공유 방식: Git LFS vs 드라이브
- [ ] 카메라 on-demand 발행이 Isaac 에서 되는지 (안 되면 저주기 상시 발행)

## Open-RMF

메인 레포는 건드리지 않고 별도 레포 `repair_rmf` 로 만든다 (nav graph · fleet adapter).
관제는 이동을 `node.mover.go(로봇, 장소)` 하나로만 부르므로 파라미터로 갈아끼운다.

```bash
ros2 run repair_control control_node --ros-args -p move_backend:=reservations   # 기본: 관제가 장소 예약
ros2 run repair_control control_node --ros-args -p move_backend:=rmf            # RMF 교통 정리 (구현 예정)
```

- fleet adapter 는 기존 `/robotN/move_to` 를 그대로 부른다 → 주행 코드 변경 없음
- `locations.yaml` 장소 이름 = nav graph waypoint 이름, `robot1~4` = fleet 로봇 이름
- 배정은 `allocator.py`, 이동은 `move_backend.py` (`RmfBackend` 에 TODO 정리)
