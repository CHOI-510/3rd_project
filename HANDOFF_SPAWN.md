# 4대 스폰 및 Bringup 인수인계

## 1차 통합 기준

B 조합을 사용한다. 기존 USD와 복제 코드는 robot1~4 스폰을 이미 구성한다. robot1 장면의 로봇 Prim, TCP, Action Graph 및 설정된 외부 센서를 복제하고 경로와 namespace를 치환한다. 그래프는 USD에 저장된 것을 사용한다. `graphs.py`의 신규 그래프 작성 경로는 TODO이며 기본 비활성이다. 별도 로봇별 USD는 필요하지 않다.

| ID / ROS namespace | 로봇 Prim | Action Graph | 충전소 / 초기 위치 (m, m, rad) |
|---|---|---|---|
| robot1 | /World/robot1 | /World/Robot1ROS2 | charge_A / -15.5, -7.7, 1.570796 |
| robot2 | /World/robot2 | /World/Robot2ROS2 | charge_B / -12.5, -7.7, 1.570796 |
| robot3 | /World/robot3 | /World/Robot3ROS2 | charge_C / -15.5, -10.3, 1.570796 |
| robot4 | /World/robot4 | /World/Robot4ROS2 | charge_D / -12.5, -10.3, 1.570796 |

중심 간 최단 거리는 설정 좌표 기준 2.6 m이다. 실제 USD collider 및 arm 자세 간섭은 GPU에서 확인한다. robot1은 복제 원본이자 유일한 /clock 발행자다. 생성 장면은 원본과 같은 디렉터리의 *_spawn.usda에 매번 생성되며 원본 레이어 내용에서 다시 시작한다. 기존 GPU 시작 잠금 및 팀 DDS 설정을 유지한다.

로봇별 /robotN/cmd_vel, /robotN/odom, /robotN/scan을 사용한다. 실제 주행용 EKF 출력은 /robotN/odometry/filtered이다. /robotN/tf 및 /robotN/tf_static에서 접두사 없는 프레임을 사용한다. AMCL은 map→odom, EKF는 odom→base_link를 담당한다. 복제 그래프의 Clock과 OdomTF는 제거하고, 선택한 장면 그래프별 OdomTF도 세션 레이어에서 비활성화한다. PhysX 옵션은 로봇별 /scan을 발행하고 저장된 scan 그래프를 비활성화한다. Collision Monitor 및 안전 정지 설정을 유지한다.

`pc_a.launch.py`는 `robots` 기본값으로 공용 설정 전체를 사용한다. 통합 래퍼는 기본 robot1,robot2와 안전 플래그 false를 유지하고 `robots` 재지정을 받는다. 로봇 Launch는 기존 `ns`에 ID를 전달한다. `sensor_odom`, `wheel_kinematics_file`, `use_sim_time`, `fake_manip`, `fake_nav`, `scan_refine` 전달을 확인했다. Ground Truth 기본값은 `sensor_odom:=false`, 시간 기본값은 `use_sim_time:=true`다. 중복 ID와 알 수 없는 ID는 시작 전에 거부한다. 복제 또는 명시적 선택에서 필수 Prim이 없으면 시작을 중단한다. AMCL 설정 임시 파일은 실행마다 분리한다.

`/robotN/move_to`, `/robotN/amcl_pose`, `/robotN/pick_place`, `/control/status`, `/work/request` 계약과 MoveTo 결과 처리를 보존했다. 현재 기준의 PC B 실제 백엔드 선택값은 `reservations`(기본) 및 `rmf`(stub)이다. 상위 담당자에게 통합 브랜치의 실제 백엔드 인자 및 FSM 허용 로봇 목록을 확인 요청한다. B에서는 robot3·robot4에 작업을 할당하지 않아야 한다.

## GPU 실행 명령

두 터미널 모두 대상 GPU 검증용 동일 ROS_DOMAIN_ID를 사용한다. 아래는 독립 도메인 158 예시다. 동일 호스트 격리에서 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST를 유지한다. 멀티 PC 통합은 팀 DDS/도메인 설정을 적용한다. Isaac 터미널에서 저장소 루트, ROS 터미널에서 해당 브랜치를 빌드한 Jazzy overlay를 사용한다. 모든 GPU 조합은 미실행이다.

| 조합 | Isaac 터미널의 로봇 인자 | ROS 터미널의 로봇 인자 |
|---|---|---|
| A 기존 2대 주행 | robot1,robot2 | robot1,robot2 |
| B 기존 4대 스폰, 2대 주행 | robot1,robot2,robot3,robot4 | robot1,robot2 |
| C 기존 4대 독립 주행 | robot1,robot2,robot3,robot4 | robot1,robot2,robot3,robot4 |
| D 센서 1대 | robot1 | robot1 |
| E 센서 2대 | robot1,robot2 | robot1,robot2 |
| F 센서 4대 | robot1,robot2,robot3,robot4 | robot1,robot2,robot3,robot4 |

A–C 예시는 아래 B의 목록을 표에 따라 조정한다.

```bash
ROS_DOMAIN_ID=158 isaacpjt/repair_shop/run_isaac.sh --headless --physics-lidar --robots robot1,robot2,robot3,robot4
ROS_DOMAIN_ID=158 ros2 launch repair_bringup pc_a_integration.launch.py robots:=robot1,robot2 sensor_odom:=false
```

D–F는 센서 파일, 실측 설정 및 주행 시작 조건이 준비될 때까지 **BLOCKED**다. 아래 D의 두 목록을 표에 따라 조정한다. 두 설정 파일에는 같은 검증된 wheel 이름과 순서를 반영한다. 현재 Launch의 wheel 설정 파일 인자는 한 번에 선택한 로봇 간 동일 파일을 사용한다. 실제 USD에서 관절 이름 또는 계수가 로봇마다 다르면 공통값을 가정하지 말고 로봇별 전달을 추가한다.

```bash
ROS_DOMAIN_ID=158 isaacpjt/repair_shop/run_isaac.sh --headless --physics-lidar --robots robot1 --sensor-odom --sensor-config /absolute/verified_sensor_input.yaml
ROS_DOMAIN_ID=158 ros2 launch repair_bringup pc_a_integration.launch.py robots:=robot1 sensor_odom:=true wheel_kinematics_file:=/absolute/verified_wheel_kinematics.yaml
```

## 센서 연결 및 재시작

계약은 `agent/sensor-input`의 `3952d8c:docs/SENSOR_INPUT_CONTRACT.md`에서 확인했다. `run_sim.py`에서 Bridge 로딩 후, 복제 Stage가 열린 상태에서 첫 reset 전에 로봇별 `sensor_input.SensorInput`을 생성한다. 설정 YAML의 최상위 키는 robotN이다. 각 설정에 `articulation_root`, `imu_parent`, `imu_frame`, `wheel_names`, `angular_velocity_variance`, `linear_acceleration_variance`를 지정하고 필요하면 `publish_hz`를 추가한다. USD 경로·관절·분산은 **USD_PARAMETER_UNCONFIRMED**다. Isaac 센서 옵션에서 모듈·설정이 빠지면 Kit 시작 전에 오류가 난다. ROS 센서 모드는 Isaac 옵션 일치 또는 외부 센서 발행자 필요를 표시하고 기본 미검증 wheel 설정을 거부한다.

센서 step에는 물리 후 콜백에서 simulation timestamp를 전달한다. 첫 reset 및 시뮬레이션 시간 역행에 sensor.reset()을 호출하고 종료 시 콜백 해제, ROS 링크·센서 close, Kit 종료 순으로 정리한다. 공식 [Isaac Sim 5.1 Simulation Manager API](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/py/source/extensions/isaacsim.core.simulation_manager/docs/index.html)를 기준으로 연결했다. 개별 리스폰은 이 진입점에 없다. 전체 재시작 시 ROS Bringup도 함께 재시작하여 EKF, AMCL, 센서 큐 및 /clock epoch를 다시 초기화한다. GUI 내부 reset의 타이밍 및 메시지 잔존은 GPU에서 확인한다.

센서 담당자에게 실제 모듈, verified USD 설정, wheel 순서 및 부모 TF 검증을 요청한다. 통합 담당자는 /robotN/imu 및 /robotN/wheel_states, wheel/odom, EKF/TF의 유효성과 단절 시 주행 차단을 확인해야 한다. 저장된 GT /odom은 센서 EKF 입력과 다른 토픽으로 남는다. 센서 EKF는 wheel/odom 및 imu를 사용하고 동일한 filtered 출력 및 TF edge의 소유자는 하나다. 양쪽 모드 인자 일치를 시작 전에 확인한다. 자동 센서 readiness/단절 정지 연동은 미완료다.

## CPU 결과 및 증거

- Run `run_20261212T164454227110Z_jeong-xps_four_robot_bringup_ad011e8b`에서 초기 목록/오류 테스트 8개 통과.
- Run `run_20261212T164528949276Z_jeong-xps_four_robot_bringup_825fa87b`에서 Ground Truth 변경 후 60개 통과.
- Run `run_20261212T164732158190Z_jeong-xps_four_robot_bringup_be58c291`에서 센서 연결 추가 후 60개 통과. py_compile 및 git diff --check 통과.
- 증거는 `experiments/four_robot_bringup/<run-id>/`의 commands.sh, report.md, metadata.json, logs/stdout-stderr.log 및 config/에 있다. 자원 CSV는 wall time 기준이다. 실제 위치·속도·센서 주기·TF 지연·GPU 메모리 및 물리 충돌 측정은 N/A. 실제 ROS 그래프와 Fake Smoke는 NOT TESTED.
- P0 `4f76a38` 및 P1 `fc3e8b1` 전체 stable patch-id는 다르다. experiments/ 범위 patch-id는 둘 다 `b2365850dc098f86e70d11e0e8840462a730f372`이고 전체 변경 범위 차이는 HANDOFF.md 이력 문맥이다. 이전 실험 증거 패치는 동일하다.

### GPU 검증 순서

A에서 기존 두 대의 MoveTo, scan, 충돌 정지와 FSM 완료 계약을 확인한다. B에서 네 Prim 및 namespace별 scan을 확인한 뒤 robot1·robot2 실주행과 FSM 시나리오를 확인한다. C는 독립 Nav2 4대 및 유일한 /clock, 로봇별 TF edge를 검증한다. 네 대 자동 양보는 사용하지 않는다. 센서 검증은 D에서 두 입력의 timestamp/주기, 정지/직진/횡이동/회전, reset 및 입력 단절을 검사한 뒤 E와 F로 확장한다.

### 변경 파일 및 코드 커밋

- Isaac 진입점 및 스폰 검증: `isaacpjt/repair_shop/run_sim.py`, `isaacpjt/repair_shop/spawn.py`
- Launch: `repair_bringup/launch/{robot,pc_a,pc_a_integration}.launch.py`
- CPU 계약 검증: `repair_bringup/test/test_spawn_bringup.py`
- Ground Truth 커밋 `c4756342f191b982a8996eee0980ee870b274643`
- 센서 연결 최종 코드 커밋 `4b35b491c44322f2c84e059d19c3d871ebe7c561`

CPU 재현은 저장소 루트에서 실행한다. 아래 명령의 run ID를 바꾸면 이전 두 비교 실행의 명령을 확인할 수 있다. 이전 결과 재현은 각 metadata.json의 기준 커밋에 해당 run의 config 스냅샷을 적용한다.

```bash
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=158 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export PYTHONPATH="$PWD/repair_common:$PWD/isaacpjt/repair_shop:$PWD/repair_navigation:${PYTHONPATH:-}"
bash experiments/four_robot_bringup/run_20261212T164732158190Z_jeong-xps_four_robot_bringup_be58c291/commands.sh
```

### 센서 모듈 공개 후 확인

센서 담당 커밋 `abf4584`의 실제 생성자와 step/reset/close 시그니처가 Bringup 호출과 일치한다. 별도 임시 디렉터리에 해당 커밋의 모듈과 테스트를 추출했다. 첫 실행 `run_20261212T165023763585Z_jeong-xps_four_robot_bringup_8bc1a667`은 테스트용 PYTHONPATH에서 ROS 경로가 빠져 수집 오류가 발생했다. Jazzy setup을 적용하고 PYTHONPATH를 보존한 `run_20261212T165033913065Z_jeong-xps_four_robot_bringup_80bf19b9`에서 6개가 통과했다. 이 검사는 모듈 CPU 단위 테스트이며 Kit 및 ROS 주행 동작은 GPU_VALIDATION_PENDING이다. 센서 커밋은 통합 담당자가 포함해야 한다.

원본 증거는 jeong-xps의 로컬 `/tmp/repair-spawn-sensor-verify/four_robot_bringup/`에 있으며 위 순서대로 202315 B, 249857 B이다. 해당 호스트에서 각 run의 commands.sh, metadata.json 및 logs/stdout-stderr.log를 열 수 있다. 공동 저장소 증거에는 명령, 메타데이터, 원본 출력 및 요약을 보존했다.
