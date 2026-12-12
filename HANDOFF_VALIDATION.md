# 주행 독립 검증 인수인계

## 기준과 P0/P1 정합성

검증 브랜치 `agent/nav-validation`, 시작 HEAD `9c5904950e9daf03b22b53a05ab9508c17cd0e5d`, Jazzy Domain 159, localhost. 처음 확인한 staged/unstaged 변경은 없었다. GitHub에서 PR #30 HEAD `556c36b43db38d984ea819eca7ab4123cd536175`와 RMF L2/L3 `4bd9bc195262c7e99df352f561a054017c4489a4`를 확인했다.

- 공통 조상 `dd374b1`. PR → P0의 기능 델타는 `locations.yaml` wait/park, `test_config.py`, footprint 검사 및 `pc_a_integration.launch.py` 변경이다. P1에서도 유지된다. `encounter_yield`와 `encounter_safety_verified` 기본값은 false이며 Collision Monitor 확인을 거친다.
- P0 `4f76a38`와 P1 대응 `fc3e8b1`의 전체 patch-id는 각각 `74a00fdfa61252358f2dbbdb50d13e0c3631b29d`, `c70ce71c9991180d42698d8928ac4afb64d97567`이다. `git cherry`는 +를 반환한다. `git diff 4f76a38 fc3e8b1 -- experiments/issue_022_nav_handoff`는 비어 있고 CPU/Fake 증거 파일 및 비교표가 동일하다. HANDOFF의 P0 문장은 유지되며 P1 진행 내용이 추가됐고, 나머지 차이는 앞선 LiDAR 작업이다. P0 검증 커밋을 다시 적용할 필요가 없다.

## 복구 및 역사적 시험

백업의 issue_022_nav_handoff 자료 167개 파일, 약 5.3 MiB를 검증 워크스페이스의 `validation_artifacts/recovered_issue_022`로 복사했다. 원본과 백업을 읽기 전용으로 조사했다. 각 확보 Run의 식별자, 실행 호스트, Git과 명령은 개인 복사본의 metadata.json/commands.sh와 [기존 비교표](experiments/issue_022_nav_handoff/comparison_report.md)에 있다. CPU/Fake Run의 물리 목적지 오차와 센서 지속 시간은 N/A다.

GPU 원시 `nav.log`, `nav_summary.json`, `measurements.csv`는 로컬 검색에서 확보하지 못했다. 해당 원시는 현 세션에서 NOT RECOVERABLE이고, GPU PC의 기존 `/tmp/repair-issue22.1k1gJY/runs` 접근 여부는 미확인이다. 아래 값은 기존 비교표의 보고값이다.

| GPU Run 식별자 끝 | 항목 | 보고 결과 |
|---|---|---|
| `fd8adb24` | PhysX 2대 초기 | 시각 혼선, TF 반복 초기화, planner/BT inactive |
| `4ef81523` | PhysX 2대 동시 | Nav2 접근 성공, 두 MoveTo 정차 timeout으로 abort. XY 0.01193/0.01218 m, 중심 간격 최소 2.955 m. 센서 관측 wall 약 300초, 로봇당 1,444개 |
| `9a7ad8c6` | 정차 판정 중간 변경 | 두 MoveTo timeout. 보고된 1초 내 이동 최대 약 3.5 mm |
| 최종 정차 판정 이후 | 2대 독립 / 동시 / 정면 교차 | 각각 GPU_VALIDATION_PENDING. 최종 MoveTo 성공 반환 증거 미확보 |

GPU Run의 정확한 SHA, 목적지, 개별 yaw 오차는 원시 자료 확보 후 확인한다. 최종 판정 코드는 목표 10 cm 및 3° 이내, 1초 동안 1 cm 및 1° 이하의 위치·방향 변화와 유효한 pose/odom을 검사한다.

## 상위 호환성

| 패키지 | 읽기 검토 결과 |
|---|---|
| Control | 공통 robots.yaml의 A–D를 등록하고 배터리 및 대기 상태로 자동 배정한다. robot4 시작 35%, 기준 40%, 충전소 대기 중 0.10 %p/s로 설정되어 약 50초 뒤 기준 도달 가능. 등록 대수와 tray/대기 칸 예약 용량은 별도다. 작업 이동은 기존 MoveTo 계약을 쓴다. |
| Database | task/robot 링크와 단계별 robot_id, 실패 및 장소 대기 이력 저장. `abort_unfinished`로 재시작 시 미완료 작업 정리. robot3/4는 같은 문자열 ID 스키마 사용. |
| GUI/Web | 공통 SystemStatus 및 작업 서비스 사용. Web 데모 데이터도 네 대다. 실제 화면, 포트 및 장치 통신은 NOT TESTED. |
| Bringup | PC A는 목록 선택 또는 공통 YAML 전체, PC B는 기본 reservations 및 RMF 선택, PC C는 비전. 센서 인수는 PC A → robot.launch. 네임스페이스별 MoveTo/AMCL/PickPlace를 유지한다. |
| RMF | 확인한 최신 브랜치에서 `rmf_backend.py`는 RMF completed, 활성 MoveTo 없음 및 최신 목표 pose를 확인한다. 취소/timeout 시 RMF 및 MoveTo 취소와 정지까지 예약 유지. Fake는 AMCL, 실 주행은 TF 및 odom freshness 경로. 별도 fleet adapter 소스/실제 등록, 재접속과 clock reset 런타임은 NOT TESTED. upstream Phase C 기록은 기존 자료이며 이번 시험과 별도다. |

### 담당자 전달 사항

- **Control, 중간** · `status_monitor.py:StatusMonitor._on_pose/_tick`, 기준 `9c59049`. AMCL 발행을 중단하면 마지막 좌표가 계속 SystemStatus에 남는 정적 경로를 확인했다. 수신시각/유효성 및 OFFLINE 표시 정책을 담당 세션에서 검토한다.
- **Bringup, 중간** · `pc_a.launch.py:robots()`, 기준 `9c59049`. `robots:=robot1,robot1`에서 기본 경로는 중복 ID를 거부하지 않고 동일 namespace를 두 번 구성한다. 일반 경로에서 launch 전 중복을 거부하도록 담당 세션에 전달한다.
- **Sensor, 높음** · `wheel_odometry.py:WheelOdometry.on_joint_state`, 기준 `9c59049`. 이전 값보다 낮은 타임스탬프는 baseline을 갱신하지 않고 무시한다. clock reset 후 이전 시각에 도달하기 전까지 wheel odom이 정지할 수 있다. 시뮬레이터 reset의 baseline/적분 정책과 첫 입력 복구를 검증한다. EKF의 reset_on_time_jump 설정과 별개다.

## GPU 검증 순서

동일 GPU PC 또는 팀 PC 구성에서 각 프로세스를 올바른 도메인과 해당 워크스페이스 overlay로 실행한다. 각 실행에 record_run.py를 적용하고 파일별 ROS/Isaac 로그, rosbag, GPU 자원, 결과 및 종료 이유를 남긴다.

1. **A** · P0 또는 검토된 통합 SHA. `isaacpjt/repair_shop/run_isaac.sh --headless --robots robot1,robot2 --physics-lidar`. clock/scan/odom/TF 확인 후 `ros2 launch repair_bringup pc_a.launch.py robots:=robot1,robot2`. 구성된 지점 좌표로 `ros2 action send_goal /robot1/move_to repair_interfaces/action/MoveTo '{x: ..., y: ..., yaw: ...}'` 실행. 양쪽 개별 후 서로 다른 목표를 동시 시험한다. active lifecycle, MoveTo success, 위 정차 오차 및 wait/park를 확인한다. 통제된 상황에서 scan 중단 후 Collision Monitor 속도 정지와 복구 로그를 보존한다.
2. **B** · 위 Isaac 실행의 목록을 `robot1,robot2,robot3,robot4`로 변경. 첫 통합 기준 PC A Nav2는 1·2만 실행. 분리된 시험 DB로 PC B의 `pc_b.launch.py db_path:=/경로/시험.db`, PC C의 `pc_c.launch.py` 실행. 4대 스폰, 1·2 실제 MoveTo, FSM 작업 요청→전달→완료→회수→복귀 및 DB를 확인한다. 네 대 전부의 실제 Nav2는 별도 실행으로 네 대 namespace를 선택하고 위치 피드백을 확인한다.
3. **C–E** · 센서 발행·USD 계수 검증 뒤 1→2→4대 순서로 `pc_a.launch.py robots:=<목록> sensor_odom:=true wheel_kinematics_file:=<검증한 YAML>`. Isaac 센서 플래그는 담당 SHA의 실제 실행 계약으로 확정한다. 로봇마다 IMU, JointState, wheel/odom 및 odometry/filtered를 관찰하고 TF/AMCL/Nav2/MoveTo 검증. 센서 단절과 clock reset은 별도 Run. 그래프 점검은 `python3 tools/experiment/check_navigation_graph.py --sensor robot1`. 4대에서 CPU/GPU/VRAM, 센서 Hz, 지연, 누락을 기록한다.
4. **F** · 같은 목표 및 시작 상태를 반복하고 `ros2 run repair_navigation odom_compare --help`로 설치 버전 인수를 확인한다. GT 별도 토픽, wheel/odom, odometry/filtered, AMCL을 공통 시뮬레이션 시각으로 비교한다. XY(m), yaw(°), drift(m), 메시지 지연(ms), 정차/주행 성공률과 표본 수를 저장한다. 측정이 누락되면 null.

A/B를 우선한다. C–F는 GPU_VALIDATION_PENDING이며 실제 USD joint 순서·행렬은 USD_PARAMETER_UNCONFIRMED다. Fake/CPU로 실제 물리 성능을 판정하지 않는다.

GPU 계측 창은 주행 조작과 별도로 다음처럼 열 수 있다. 벽시계 제한 직후 bag metadata를 확인하고 실제 관측 topic/rate를 검토한다.

```bash
python3 tools/experiment/record_run.py run --experiment nav_gpu --issue '#30' \
  --purpose 'Phase A 동시 MoveTo 관측' --condition 'PhysX, GT, 2 robots' \
  --output /경로/실험저장소 -- bash tools/experiment/capture_navigation_bag.sh 300 robot1 robot2
```

## 합성 센서 차단 원인

**Sensor, 높음** · Jazzy 기반 `9c59049`, `WheelOdometry.__init__`. 정상형/clock-reset형 둘 다 초기화 단계에서 종료했다. `declare_parameter('wheel_names', [])`의 배열 타입이 BYTE_ARRAY로 추론되어 ROS의 STRING_ARRAY override를 거절한다. `wheel_rate_matrix`도 빈 배열 선언을 사용하므로 STRING_ARRAY/DOUBLE_ARRAY 타입을 명시하고 실제 launch YAML을 통해 재검증해야 한다. 따라서 JointState 수신, gap 복구, clock reset, EKF/IMU 및 실제 TF는 이번 런타임에서 NOT TESTED다. 실센서 계수는 구성하지 않았다.

`check_synthetic_wheel_odom.py`는 성능 측정용이 아닌 합성 시험이다. 설정 초기화 수정 후 기본 실행으로 1 m/s, 0.1 s 메시지 간격 및 0.1 m 적분과 gap 복구를 확인하고, `--clock-reset`으로 /clock 역점프 이후 새 시간대에서 발행 재개를 확인한다.

## 독립 실행 결과 및 재현

[Run 비교표와 manifest](experiments/nav_validation/comparison_report.md). CPU 145개 통과, 독립 colcon 11개 패키지 빌드, wheel_odometry/odom_compare 설치 확인. Fake Run `run_20261212T164833364051Z_jeong-xps_nav_validation_3071919b`에서 네 대의 MoveTo/PickPlace/AMCL 및 SystemStatus 등록을 확인했다. robot1·robot2가 작업을 완료했고 SQLite에서 T001 SUCCESS, 각 성공 단계 11건과 tray 대기 처리 두 건을 확인했다. 기록기 전체 wall 168.489초. Fake 4대 각각 작업 완료, 오류/취소/OFFLINE/재접속 주입, GUI/Web 실행, 진짜 TF 및 센서 EKF/IMU는 NOT TESTED다.

저장소 루트에서 재현한다. 설치가 없으면 먼저 `(cd ../.. && colcon build --symlink-install --parallel-workers 2)`를 실행한다.

```bash
source /opt/ros/jazzy/setup.bash
source ../../install/local_setup.bash
export ROS_DOMAIN_ID=159 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export ROS_HOME="$PWD/../../ros_home" ROS_LOG_DIR="$PWD/../../ros_logs"
python3 tools/experiment/record_run.py run --experiment nav_validation --issue '#30' \
  --purpose 'Fake FSM 및 ROS 인터페이스' --output ../../validation_artifacts \
  -- bash tools/experiment/run_fake_navigation_smoke.sh
```

최종 통합은 두 담당자가 확정한 완료 SHA 또는 사용자의 명시적 통합 지시 이후 진행한다. 해당 단계에서 센서 시작 인자, reset 훅, Jazzy 파라미터 타입 및 spawn/launch 변경을 먼저 검토한다.
