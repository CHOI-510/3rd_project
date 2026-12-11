# rokey10_b2_3rd_project · 정비소 어시스턴트 로봇

Isaac Sim 디지털 트윈 정비소에서 모바일 매니퓰레이터 4대가 작업자에게 부품·공구를 가져다주고,
정비가 끝나면 폐부품 회수와 공구 반납까지 하는 다중 로봇 시스템. (ROKEY 10기 B조 2팀 · 협동 3)

## 구성 및 담당

| 파트 | 담당 · 실행 위치 | 역할 |
|---|---|---|
| [repair_interfaces](repair_interfaces/README.md) | 은정 · PC A/B/C 공통 | ROS 메시지, 서비스, 액션 |
| [repair_common](repair_common/README.md) | 은정 · PC A/B/C 공통 | 토픽 이름과 장소·로봇·품목 설정 |
| [repair_control](repair_control/README.md) | 은정 · PC B | 배정, 재고 정책, 관제 FSM |
| [repair_database](repair_database/README.md) | 은정 · PC B | 관제 프로세스의 SQLite 저장 및 리포트 |
| [repair_gui](repair_gui/README.md) | 은정 · PC B | 관리자 PyQt 화면 |
| [repair_web](repair_web/README.md) | 은정 · PC B / 태블릿 브라우저 | 작업자 웹과 rosbridge |
| [repair_navigation](repair_navigation/README.md) | 우현 · PC A | MoveTo와 Nav2 어댑터 |
| [repair_manipulator](repair_manipulator/README.md) | 지환 · PC A | PickPlace와 팔 제어 (Isaac 팔 코드 `arm_link.py` · `arm_motion.py` 포함) |
| [repair_vision](repair_vision/README.md) | 지환 · PC C | 로봇 4대 공용 Detect |
| [repair_equipment](repair_equipment/README.md) | 상엽 · PC A | 리프트 1 · 2 · 지게차 · 차량 서버 (fake · Isaac bridge) · 관제 GUI 에서 수동 조작 |
| [repair_bringup](repair_bringup/README.md) | 은정 · PC A/B/C | PC별 실행 및 fake 통합 launch |
| [isaacpjt](isaacpjt/README.md) | 상엽(장면 · 스폰 · 에셋) · 지환(팔) · 우현(주행 그래프) · PC A GPU | Isaac Sim 장면과 표준 ROS 2 브리지 |

PC A는 Isaac과 주행·팔을 맡고, PC B는 관제·DB·화면을 실행한다. PC C는 비전 서버를 실행한다.
장비(리프트 1 · 2 · 지게차 · 차량)는 관리자 GUI · CLI 에서 수동 조작한다. 1차 통합에서는 켜고 싶은 장비만 부분 실행 ([장비](docs/EQUIPMENT.md)).
Open-RMF는 외부 `repair_rmf` 저장소에서 연동할 예정이다.

**처음이면 [환경 세팅 · 실행](docs/SETUP.md) → 내 할 일은 [MERGE.md 「1차」](docs/MERGE.md) → 큰 그림은 [로드맵](docs/ROADMAP.md).**

[아키텍처](docs/ARCHITECTURE.md) · [인터페이스](docs/INTERFACES.md) · [DB](docs/DATABASE.md) ·
[장비](docs/EQUIPMENT.md) · [테스트](docs/TESTING.md) · [통합 절차](docs/MERGE.md) · [로드맵](docs/ROADMAP.md)

## 빠른 시작 — 노트북 한 대로 전체 흐름 확인

Ubuntu 24.04와 ROS 2 Jazzy 환경에서 실행한다. 아래 명령으로 준비한 뒤 테스트할 때는 레포 디렉터리로 이동한다.

```bash
mkdir -p ~/3rd_project_ws/src && cd ~/3rd_project_ws/src
git clone https://github.com/CHOI-510/rokey10_b2_3rd_project.git repair_project   # 폴더 이름은 repair_project 로 통일
sudo apt install python3-colcon-common-extensions python3-pyqt5 python3-pytest python3-yaml ros-jazzy-nav2-msgs ros-jazzy-rosbridge-server
# 외부 저장소를 repair.repos로 가져올 때는 python3-vcstool도 설치
source repair_project/setup_env.sh b local                              # 빌드는 ~/3rd_project_ws 에서 됨
ros2 launch repair_bringup fake_all.launch.py
```
GUI 에서 부품A + 드라이버 체크 → 작업 요청 → 로봇 2대가 가져와 정비구역 트레이에 놓고 **작업장 옆 대기 칸에서 대기** →
작업이 "정비 중"이 되면 정비 완료 → **같은 로봇**이 트레이에서 폐부품 · 드라이버를 회수 · 반납 → 복귀.
(0.5차 축소판 "두고 바로 복귀 → 회수 때 재배정" 은 `locations.yaml` 의 `scenario.after_deliver: return`)

실패 테스트: `ros2 param set /robot1/fake_pick_place_server fail_rate 0.5`

### 화면 두 가지

| | 관리자 GUI (PyQt) | 작업자 웹 (태블릿) |
|---|---|---|
| 실행 | `pc_b.launch.py` (기본) | `pc_b.launch.py web:=true` |
| 접속 | PC B 화면 | 같은 네트워크에서 `http://<PC B IP>:8080` (여러 대 동시) |
| 연결 | 직접 ROS 노드 | rosbridge :9090 (관제 인터페이스만 허용) |

웹 화면만 미리 보기 (ROS 없이): `cd repair_web/web && python3 -m http.server 8080` → `http://localhost:8080/?demo=1`

### DB

PC B의 관제가 `repair_database`의 Python API를 호출해 `~/.ros/repair.db`에 재고, 작업, 단계, 이벤트를 기록한다.
DB 노드 없이 GUI와 웹은 관제의 서비스와 상태 토픽을 사용한다. fake 통합은 `/tmp/repair_fake.db`를 사용한다.

```bash
ros2 run repair_database db_report
ros2 run repair_database db_report --db /tmp/repair_fake.db --csv /tmp/repair-report
```

기존 `ros2 run repair_control db_report`도 동작한다. 데이터 초기화와 통계 정의는 [DB 문서](docs/DATABASE.md)를 참고한다.

### CLI (GUI 없이)

```bash
ros2 run repair_control cli status                    # 로봇 · 작업 · 재고
ros2 run repair_control cli request part_A driver     # 작업 지시 (자동 배정)
ros2 run repair_control cli request part_A --robots robot3   # 로봇 지정
ros2 run repair_control cli done T001                 # 정비 완료
ros2 run repair_control cli cancel T001               # 작업 취소
ros2 run repair_control cli summon robot3 lift_1_wait   # 소환
ros2 run repair_control cli estop on                  # 해제는 estop off
ros2 run repair_control cli stock part_A 3            # 재고 +3
ros2 run repair_control cli smoke                     # 한 사이클 자동 확인
```

## 테스트

```bash
cd ~/3rd_project_ws/src/repair_project
./test.sh            # 단위 테스트 — 관제 로직(배정 · 시나리오 · 실패 · 비상정지), SQLite, YAML 일관성. 빌드 전에도 됨
./test.sh --smoke    # + fake 전체를 GUI 없이 띄워 요청 → 정비 완료 → SUCCESS 까지 (source setup_env.sh b local 먼저)
```

- yaml(좌표 · 장소 이름)을 고쳤으면 PR 전에 꼭 `./test.sh`. 장소 이름 오타를 잡아준다.
- 통합 날에는 일부만 fake 로: `pc_a.launch.py fake_manip:=true` (주행만 진짜) · `fake_nav:=true` (팔만 진짜). 절차는 [docs/MERGE.md](docs/MERGE.md)
- fake 통과가 실제 환경 성공을 뜻하지는 않는다. 접점(이름 · 메시지 · 순서)이 맞는지 확인하는 용도.

## 인터페이스

GUI와 웹은 `/control/status`를 구독하고 `/work/request` 등 관제 서비스를 호출한다.
관제는 `/robotN/move_to`, `/robotN/pick_place`, `/vision/detect`를 사용한다.
요청·응답 필드, namespace, Isaac 표준 토픽은 [인터페이스 문서](docs/INTERFACES.md)를 참고한다.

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
8. 장면 · 에셋 USD 는 git 에 올린다 (상대경로 · 파일 하나 100 MB 이하). 장면 USD 는 병합이 안 되니 고치기 전에 공지. 모델(`.pt`) 은 드라이브 공유.

## 지금 목표 · 1차 통합 (12/14 월 오전)

로봇 4대 spawn · robot1 · robot2 동시 출동 · **진짜 인식 + 실제 파지**로 부품A + 드라이버 운반 → 작업장 옆 대기 → 정비 완료 → 같은 로봇이 회수 → 복귀 한 사이클.
파트별 할 일 · 완료 기준 · 집 PC 단독 테스트 순서는 **[docs/MERGE.md 「1차」](docs/MERGE.md)** 에 있다. 주말에 각자 본인 PC 에서 완료 기준까지 확인하고 PR.

| 누구 | 1차까지 |
|---|---|
| **지환** | 손목 카메라 토픽 · `detect_server.py` 진짜 구현 · 실제 파지 (`grasp_mode: physics`) · 놓을 곳 prim 기준 놓기 |
| **우현** | robot1 · 2 Nav2 동시 주행 (여유 되면 4대) · `stock` · `waste` · `*_wait` 실제 좌표 · 작업장 대기 칸 2개 · 라이다 팔 필터 |
| **상엽** | 4대 spawn 확인 · 장면에 부품A · 드라이버 · 폐부품과 놓을 곳 prim 배치 · 드라이버 에셋 → 리프트 2대 · 지게차 Isaac 구현 ([장비](docs/EQUIPMENT.md)) |
| **은정** | ~~작업장 옆 대기 모드 · 장비 수동 조작~~ · 재시작 시 작업 정리 · 재시도 간격 · OFFLINE 표시 · 배터리 값 · 1차 launch |

0.5차 (12/11 · robot1 · 소환 방식이라 팀 내부적으로는 0.3차 · 트레이에 두고 복귀하는 축소판 한 사이클 SUCCESS) 실행 순서와 바꾼 것은 [MERGE.md 「0.5차 통합 결과」](docs/MERGE.md#05차-통합-결과-1211--성공).

## 결정 사항 (12/11)

- [x] **TF 규칙**: TF 토픽을 namespace 안으로 `/robotN/tf`, `/robotN/tf_static`. 프레임 이름엔 접두사 없음 (`map` · `odom` · `base_link` · `laser`). Nav2 bringup 의 `/tf → tf` remap 과 맞음
- [x] **팔 (0.5차 ~ 1차)**: Isaac 이 팔 동작을 직접 실행, `pick_place_server` 는 액션 ↔ `/robotN/arm_cmd` · `arm_result` (std_msgs/String) 번역. 형식은 [인터페이스 문서](docs/INTERFACES.md). IK → `joint_command` 방식은 1차 이후 (지환) → MoveIt 계획은 [로드맵](docs/ROADMAP.md#moveit--최종-목표-)
- [x] **에셋 공유**: USD 는 git (12/12 변경 · 통합 장면 포함) · `.pt` 는 드라이브
- [ ] 측위: AMCL 우선 → 시뮬에서 안 잡히면 Isaac 정답 위치로 `map → odom` 고정 (가상 측위) → 천장 카메라 + 태그는 확장 후보
- [ ] 인식 재확인 단계 (pre-grasp 에서 한 번 더 Detect) — 비전 진짜 붙일 때
- [ ] 카메라 on-demand 발행 가능 여부 (안 되면 저주기 상시 발행)

## ROS_DOMAIN_ID (팀 배정 136 ~ 142)

| 용도 | ID |
|---|---|
| 통합 · 기본값 (`setup_env.sh`) | 136 |
| 상엽 GPU 단독 | 137 |
| 우현 GPU 단독 | 138 |
| 상엽 개인 · 우현 개인 | 139 · 140 |
| 은정 개인 · 지환 개인 | 141 · 142 |

단독 테스트는 `source setup_env.sh a` 뒤 `export ROS_DOMAIN_ID=<ID>` (Isaac 터미널도 같은 값). 같은 네트워크에서 같은 ID 로 robot1 을 각자 띄우면 토픽이 섞인다.

## Open-RMF

별도 저장소 `repair_rmf`에 nav graph와 fleet adapter를 둘 예정이다. 기반 데모는 [OpenRMF_Jazzy_Demo](https://github.com/CHOI-510/OpenRMF_Jazzy_Demo) · 연결 계획과 DDS 차이는 [로드맵](docs/ROADMAP.md#관제--open-rmf---확장).
관제는 `node.mover.go(로봇, 장소)`를 통해 이동한다. 현재 실행 가능한 백엔드는 `reservations`이며, `rmf`를 선택하면 오류를 기록하고 이동에 실패한다.

```bash
ros2 run repair_control control_node --ros-args -p move_backend:=reservations   # 기본: 관제가 장소 예약
```

- fleet adapter 는 기존 `/robotN/move_to` 를 그대로 부른다 → 주행 코드 변경 없음
- `locations.yaml` 장소 이름 = nav graph waypoint 이름, `robot1~4` = fleet 로봇 이름
- 배정은 `allocator.py`, 이동은 `move_backend.py` (`RmfBackend` 에 TODO 정리)
