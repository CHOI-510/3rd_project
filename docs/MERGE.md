# 통합 절차 (12/11 0.5차 · 12/14 1차 · 12/15 2차)

## ★ 1차 (12/14 월 오전) · 지금 목표

처음 세팅 · 실행 방법은 [SETUP.md](SETUP.md).

**시나리오** (관제 설계도 그대로): 로봇 4대 충전소 spawn → GUI 에서 lift_1 에 **부품A + 드라이버** 요청 →
배터리 순 2대 출동 (robot1 · robot2) → 각자 stock / tool_rack 에서 **인식 → 실제 파지** → lift_1_tray 에 놓기 → **작업장 옆 대기 칸에서 WAITING** (동기화 ①) →
작업 ASSISTING → GUI 정비 완료 → **같은 2대**가 트레이에서 폐부품 · 드라이버 회수 → waste · tool_rack 에 놓기 → 충전소 복귀 (동기화 ②) → SUCCESS.
실패 처리는 관제 규칙 (MOVE 재시도 · PICK 재인식 · 단계 타임아웃).

| | 0.5차 (12/11 · 완료) | 1차 (12/14) |
|---|---|---|
| 로봇 | robot1 1대 | 4대 spawn · robot1 · robot2 동시 출동 |
| 비전 | fake | **진짜 Detect** (손목 D455 → base_link 좌표) |
| 파지 | 소환 (`grasp_mode: attach` · teleport) | **실제 파지** (`physics` · 장면 속 실제 물체 위치) |
| 놓기 | 로봇 기준 고정 offset | 장면의 트레이 · 공구정리대 · 폐기물 저장소 prim |
| 놓은 뒤 | 충전소 복귀 · 정비 완료 때 로봇 재배정 (축소판) | **작업장 옆 대기** · 정비 완료 때 같은 로봇이 회수 (원래 설계) |
| 품목 | 스패너로 드라이버 대신 | 부품A · 드라이버 · 폐부품 |

### 파트별 할 일 · 완료 기준 (주말 각자 · 본인 PC 에서 확인 후 PR)

| 누구 | 범위 | 할 일 | 완료 기준 |
|---|---|---|---|
| **지환** · 팔 · 비전 | `repair_manipulator` · `repair_vision` · Isaac 팔 (`arm_link.py` · `arm_motion.py` · `sim_config.yaml` 의 `grasp_mode` · `arm` · `items` · `place_targets`) | ① 손목 D455 → `/robotN/wrist_cam/{rgb,depth,camera_info}` 발행 (복제 로봇도 robotN 으로) ② `detect_server.py` 진짜 구현 (YOLO 등 → `robotN/base_link` PoseStamped · 미검출 실패 반환) ③ `grasp_mode: physics` + 실제 물체 위치에서 집기 · 놓을 곳 prim 기준 놓기 ④ Detect 좌표를 팔까지 넘기는 방법 확정 (`arm_cmd` 형식이 바뀌면 [INTERFACES](INTERFACES.md) 수정 · 은정 리뷰) ⑤ Isaac 재시작 시 `arm_cmd` id 대응 · `_HOME` 을 라이다 위로 | 집 PC robot1 한 대: 진짜 주행 + 진짜 팔 + 진짜 비전 + 관제로 `driver` 한 사이클 SUCCESS → 이어서 `part_A` (폐부품 회수 포함) SUCCESS |
| **우현** · 주행 | `repair_navigation` · Nav2 params · `locations.yaml` 좌표 | ① robot1 · robot2 namespace Nav2 (`pc_a.launch.py robots:=robot1,robot2` · AMCL 초기 위치는 launch 가 충전소로 넣어 줌 → 복제 로봇에서 측위 확인) ② robot1 · robot2 동시 주행 · 서로 회피 ③ `stock` · `waste` · `*_wait` 실제 좌표 (지금 임시값) + 작업장 **대기 칸 2개** `lift_1_park_1` · `_2` (지금 임시 좌표) ④ 라이다 자기 팔 필터 → collision_monitor 재활성 ⑤ 작업장 출발 버벅임 · tool_rack 정차 거리 | `fake_manip:=true` 로 robot1 · robot2 가 stock / tool_rack → lift_1_tray → 충전소를 **동시에** MoveTo 성공 · `./test.sh` 통과 · (여유) `robots:=robot1,robot2,robot3,robot4` 4대 동시 · GPU 부하 기록 |
| **상엽** · 환경 · 에셋 | `isaacpjt` 장면 · 스폰 · 에셋 · `repair_equipment` | ① 4대 복제 spawn 확인 (로봇별 토픽 분리 · `/clock` 하나 · GPU 부하) ② 장면에 실제 물체 배치: 부품A (stock) · 드라이버 (ToolTable) · 폐부품 (트레이) ③ 놓을 곳 prim: lift_1 트레이 · 공구정리대 · 폐기물 저장소 → 경로를 `sim_config.yaml` 에 ④ 드라이버 에셋 (지금 스패너로 대신) · 지환님과 2F-140 파지 확인 ⑤ **장비**: 리프트 2대 장면 배치 → `equipment_link.py` (리프트는 구현돼 있음 · 경로만) → 지게차 `ForkliftMotion` → (여유) 차량 입출고 · [장비 문서](EQUIPMENT.md) | ①~④ 장면을 열면 4대 + 물체 + 놓을 곳 prim, 지환님이 그 prim 으로 집기 · 놓기 성공 (먼저) · ⑤ GUI 버튼으로 Isaac 리프트가 오르내림 |
| **은정** · 관제 | `repair_control` · `gui` · `web` · `bringup` · `common` | ~~⓪ 작업장 옆 대기 모드 · 로봇별 AMCL 초기 위치 · `pc_a robots:=` · 장비 수동 조작 (관제 · GUI · CLI · fake · bridge)~~ (12/12 완료) ① 관제 재시작 시 미완료 작업 정리 (0.5차 T001 고아) ② PICK 재시도 간격 · 재인식 (지금 1 초 안에 2회 끝남) ③ 하트비트 없는 로봇 OFFLINE 표시 ④ 배터리 모델 · `robots.yaml` 1차 값 ⑤ 재고 최소치 알림 | `./test.sh --smoke` + 통합 장면에서 2대 동시 시나리오 · GUI 와 웹 상태 일치 |

### 통합 장면 USD 규칙

- 통합 장면 `isaacpjt/repair_shop/assets/environment_setting_robot1_nav_05.usd` 와 에셋 USD 는 **git 에 있다** (클론만 하면 열림 · 머티리얼 일부는 Isaac 클라우드라 인터넷 필요).
- 장면 USD 는 바이너리라 **git 병합이 안 된다.** 고치기 전에 단톡 공지 · 한 번에 한 사람. 가능하면 장면 대신 `sim_config.yaml` · 코드 (`graphs.py` · `spawn.py`) 로 바꾼다.
- 새 에셋은 장면 기준 상대경로 (`tools/collect_scene.py`) · 파일 하나 100 MB 이하. 1차부터 `.gitignore` 가 USD 를 막지 않는다 (`*_spawn.usda` 만 제외).

### 집 PC 단독 테스트 (robot1 한 대)

본인 파트만 진짜, 나머지는 fake 로 관제까지 한 사이클 돌려 본다. 한 PC 라 `local` · 도메인 136 그대로 (`run_isaac.sh` 가 136 고정).

```bash
# 0. (선택 · 커밋 X) 가볍게: sim_config.yaml 의 spawn_from_config: false → robot1 만 뜸
# 1. Isaac — Isaac 이 ~/isaacsim 에, 레포가 ~/3rd_project_ws/src/repair_project 에 있어야 함 (run_isaac.sh 가정)
isaacpjt/repair_shop/run_isaac.sh                      # 창 뜨면 Play → 팔 접히는지 확인
# 2. robot1 주행 + 팔 (실제 파지는 로봇이 진짜로 물체 앞에 서야 하므로 주행도 진짜)
source setup_env.sh a local
ros2 launch repair_bringup robot.launch.py ns:=robot1                 # 주행만 볼 땐 fake_manip:=true
# 3. 비전 (구현 전엔 use_fake:=true)
ros2 launch repair_bringup pc_c.launch.py
# 4. 관제 + GUI
ros2 launch repair_bringup pc_b.launch.py
ros2 run repair_control cli request driver --robots robot1             # 또는 GUI: 드라이버만 체크 · robot1 지정
```

- 대기 칸(`lift_1_park_*`) 좌표가 아직 임시라 벽 · 물체와 겹칠 수 있다. 우현님 좌표가 들어오기 전엔 `locations.yaml` 의 `scenario.after_deliver: return` 으로 바꿔서 테스트 (커밋 X).
- 로봇을 지정하지 않으면 관제가 robot2 까지 배정한다 → robot2 서버가 없으면 그 단계는 실패. 단독 테스트는 **robot1 지정**.
- Isaac 재시작 = 2 ~ 4 도 재시작 (시뮬 시간 · `arm_cmd` 번호 초기화). `arm_cmd` 수동 발행은 `901 pick driver` 처럼 큰 번호.

---

## 2차 이후 · 전체 그림은 [ROADMAP.md](ROADMAP.md) (비전 3종 · MoveIt · RMF · 협동 · 판단 포함)

## 2차 준비 (12/15 ~) · 관제 쪽은 미리 해 둠

- 장비 수동 조작 (리프트 1 · 2 · 지게차 · 차량 2대) · 정비구역 상태 · 차량 입출고 규칙 · `require_vehicle` → [장비 문서](EQUIPMENT.md)
- Isaac 쪽 남은 것 (상엽): 지게차 `ForkliftMotion` · 차량 `VehicleMotion` · 건물 밖 주차 자리 `parking_1 · 2` 좌표
- 그다음: 입고 → 리프트 → 작업 → 출고를 자동으로 이을지, Open-RMF (lift · door) 로 붙일지

## 0.5차 (12/11) · robot1 한 대 · 완료 (기록)

시나리오: GUI 에서 드라이버 요청 → 공구정리대에서 집어 작업장 트레이에 놓고 복귀 → 정비 완료 → 트레이에서 집어 공구정리대에 놓고 복귀.
관제 코드는 그대로, 비전은 fake, 팔은 Isaac bridge + **attach 파지** (`isaacpjt/repair_shop/README.md`).

### 각자 할 일 → 각자 브랜치 · PR

| 누구 | 브랜치 예 | 할 일 |
|---|---|---|
| 우현 | `chore-<이슈>-locations-0.5` | 장면 USD 를 드라이브로 공유하고 `sim_config.yaml` 의 `env_usd` · `robots[0].prim` 만 수정. 공구정리대 · 작업장 정차 위치에 robot1 을 세우고 `ros2 topic echo /robot1/amcl_pose --once` → `repair_common/config/locations.yaml` 의 `tool_rack` · `lift_1_tray` (+ `*_wait`, `charge_A`). `./test.sh` |
| 상엽 | `feat-<이슈>-arm-motion` | `arm_motion.py` 의 `goto` · `gripper` · `home` 채우기 (지금 pick 스크립트 코드 옮기기). `sim_config.yaml` 의 `robots[0].tcp_prim` · `arm` · `items` · `place_targets` 만 수정 |

팔은 **소환 방식**: 로봇 앞 고정 위치로 내려가 닫으면 공구가 그리퍼 안으로 들어온다 → 상엽 테스트 장면 · 공구 위치와 무관하게 우현 장면에서 바로 동작. 두 사람은 `sim_config.yaml` 에서 **서로 다른 줄만** 고친다 (충돌 방지).

### 실행

PC A의 `isaacpjt/repair_shop/assets/`에 팀 공유 파일
`environment_setting_robot1_nav_05.usd`를 둔다. Isaac 실행기에서 저장된
RTX LiDAR 그래프를 열며 ROS2의 EKF, AMCL, MoveTo 미세정렬은 실제 주행
launch에서 함께 올라온다. 두 PC A 터미널에서 동일한 ROS 도메인을 사용한다.
개인 주행 확인은 138, 팀 통합 기본값은 136이다. PC A의 ROS 환경에는
`ros-jazzy-nav2-bringup`과 `ros-jazzy-robot-localization`이 필요하다.

```bash
# PC A · Isaac 터미널 (우현 PC · 통합 장면)
isaac_ros && cd ~/3rd_project_ws/src/repair_project && isaac_python isaacpjt/repair_shop/run_sim.py
# PC A · ROS 터미널 (안 되는 쪽은 fake_nav:=true / fake_manip:=true)
ros2 launch repair_bringup robot.launch.py ns:=robot1 fake_nav:=false fake_manip:=false
# PC C · 비전 fake
ros2 launch repair_bringup pc_c.launch.py use_fake:=true
# PC B · 관제와 GUI
ros2 launch repair_bringup pc_b.launch.py
```

주행만 먼저 볼 때는 `fake_manip:=true`로 실행한다. `/robot1/scan`,
`/robot1/odometry/filtered`, `/robot1/amcl_pose`가 들어온 뒤 목표를 보낸다.

단계 확인: `move_to`(tool_rack) → `arm_cmd "1 pick driver"` → `move_to`(lift_1_tray) → `arm_cmd "2 place tray"` → GUI 한 사이클.

0.5차 당일에는 PC B에서 관제가 읽는 로컬 `robots.yaml`에 robot1만 남기고 `drain_moving`을 낮춘다. 회수 단계 재배정 때 배터리 기준 미달을 방지한다. 이 로컬 변경은 커밋하지 않는다.

## 전날까지

- [ ] 은정이 인터페이스 버전을 확인하고 팀 변경을 리뷰 후 PR로 머지한다.
- [ ] 상엽·우현이 시뮬레이터와 `locations.yaml` 좌표를 대조한다. 지환은 팔 preset·비전 모델과 TF를 확인한다.
- [ ] 각자 `./test.sh`, 빌드, `./test.sh --smoke`를 진행한다. real 기능이 준비되지 않은 단계는 해당 fake로 통합한다. [테스트](TESTING.md)

## 모든 PC에서 동일 환경 맞추기

```bash
cd ~/3rd_project_ws/src/repair_project
git switch main
git pull --ff-only
git rev-parse --short HEAD                     # 세 PC가 같은 값인지 서로 확인
cd ~/3rd_project_ws && rm -rf build install log  # 예전 인터페이스 빌드가 남지 않게 클린 빌드
source src/repair_project/setup_env.sh a       # PC A는 a, PC B는 b, PC C는 c
```

인터페이스(`repair_interfaces`)가 바뀐 뒤에는 세 PC 모두 클린 빌드한다. 한 PC라도 이전 정의로 빌드되어 있으면 메시지가 맞지 않아 통신이 안 된다.

팀이 합의한 feature 빌드를 시험할 때는 같은 브랜치·커밋을 사용한다. 유선 IP가 `fastdds_whitelist.xml`의 10.10.0.1~5에 있는지 확인하고 `ROS_DOMAIN_ID=136`, `RMW_IMPLEMENTATION=rmw_fastrtps_cpp` 설정으로 상대 PC의 토픽이 보이는지 확인한다. 단일 PC 시험은 `local` 인자를 사용한다.

## 의존 기능부터 교체

| 단계 | 실행 | 통과 조건 |
|---|---|---|
| Isaac · PC A · 상엽 | 별도 Isaac 터미널에서 [run_sim.py](../isaacpjt/repair_shop/README.md) | 로봇별 센서·관절 토픽과 스폰 확인. 현재 그래프·스폰 TODO |
| 주행 · PC A · 우현 | `ros2 launch repair_bringup pc_a.launch.py fake_manip:=true` | 별도 Nav2에서 MoveTo 성공·실패·취소, `amcl_pose` 확인 |
| 비전 · PC C · 지환 | `ros2 launch repair_bringup pc_c.launch.py` | Detect 성공 시 base frame 좌표 확인. 현재 real은 실패 반환 |
| 팔 · PC A · 지환 | `ros2 launch repair_bringup pc_a.launch.py fake_nav:=true` | 지정 preset에 실제로 배치. 현재 real은 실패 반환 |
| 관제 · PC B · 은정 | `ros2 launch repair_bringup pc_b.launch.py web:=true` | GUI·웹에서 작업 상태 일치, smoke 성공, SQLite 이력 조회 |

```bash
ros2 action send_goal /robot1/move_to repair_interfaces/action/MoveTo '{x: 0.0, y: 3.0, yaw: 1.57}'
ros2 service call /vision/detect repair_interfaces/srv/Detect '{robot_id: robot1, item: part_A}'
ros2 action send_goal /robot1/pick_place repair_interfaces/action/PickPlace '{mode: 1, item: part_A, preset: tray}'
ros2 run repair_control cli status
ros2 run repair_control cli smoke
ros2 run repair_database db_report
```

통합 시험 기록을 운영 DB에서 분리해야 하면 PC B launch에 `db_path:=/tmp/repair_integration.db`를 지정하고 리포트에도 같은 경로를 전달한다. 문제가 난 기능의 launch를 종료한 뒤 `fake_nav:=true`, `fake_manip:=true` 또는 PC C의 `use_fake:=true`로 교체한다. 수정은 feature 브랜치와 리뷰 PR을 사용한다.

막힌 지점 · 원인 · 해결은 이슈로 남긴다 (라벨 `fix`). 발표의 트러블슈팅 자료가 된다.

## 2차 장비 후보

PC A에서 [장비 fake](EQUIPMENT.md)를 독립 실행한다. 실제 환경 스폰·구동·정지·상태 검증과 관제 연결이 준비되면 팀 리뷰에서 통합 여부를 정한다.

## 0.5차 통합 결과 (12/11 · 성공)

robot1 · 스패너 소환 방식으로 GUI 요청 → tool_rack pick → lift_1_tray place → 복귀 → 정비 완료 → 회수 → SUCCESS 한 사이클 확인.

### 실행 순서 (꼭 이 순서)
1. PC A 터미널 1: `isaacpjt/repair_shop/run_isaac.sh` → 창 뜨면 **Play** → 팔이 접히는지 확인
   (시스템 ROS 를 source 한 터미널에서 Isaac 을 그냥 실행하면 rclpy 충돌로 죽는다. 이 스크립트가 정리한다)
2. PC A 터미널 2: `source setup_env.sh a && ros2 launch repair_bringup robot.launch.py ns:=robot1 fake_nav:=false fake_manip:=false`
3. PC B: `pc_c.launch.py use_fake:=true` → `pc_b.launch.py` → GUI 에서 요청

### 규칙
- Isaac 재시작 = 터미널 2 · 관제도 재시작 (시뮬 시간 · arm_cmd 번호 초기화)
- 통합 중 `arm_cmd` 수동 발행 금지 (번호 중복 → Isaac 이 무시). 테스트는 `901 pick wrench` 처럼 큰 번호
- `initialpose` 는 로봇이 충전소가 아닐 때만

### 통합하며 바꾼 것
- 팔: 시작 · 매 pick/place 뒤 home(주행 자세)으로 접고 응답, 주행 중 공구가 그리퍼를 따라감 (`run_sim.py`)
- 소환 위치: 루트 prim(스폰 자리 고정) 대신 움직이는 `base_link` 기준 (`arm_link.py`)
- Nav2: collision_monitor Stop 끔(임시) · 라이다 0.8 m 이내 점 장애물 제외 · 속도 0.8 m/s · 회전 1.5 rad/s (`nav2_params.yaml`)
- 관제 MoveTo 타임아웃 300 s · inventory 에 wrench · driver/wrench 모두 스패너 USD

### 1차 전 TODO
- 라이다 자기 팔 필터 → collision_monitor 재활성 / `_HOME` 을 라이다 위로
- 작업장 출발 버벅임 · tool_rack 정차 거리
- arm_cmd id 재시작 대응 · sim_config 절대경로 · 에셋 관리(LFS/드라이브)
- 실제 Detect · robot2 · robots.yaml 원복
