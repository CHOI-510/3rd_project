# Isaac Sim 센서 입력 연결 계약

`isaacpjt/repair_shop/sensor_input.py`의 `SensorInput`을 센서 모드에서만
로봇마다 생성한다. ROS 2 Bridge를 켜고 Kit를 업데이트한 후, 첫 Play/reset
전에 생성한다. 기존 Isaac 내부 ROS Python 환경을 사용한다.

```python
sensor = SensorInput(
    stage=stage, namespace=robot["name"], robot_prim=robot["prim"],
    articulation_root=verified_articulation_path,
    imu_parent=verified_rigid_body_path,
    imu_frame=verified_imu_frame,
    wheel_names=verified_wheel_names,
    angular_velocity_variance=verified_gyro_variances,
    linear_acceleration_variance=verified_accel_variances,
    publish_hz=30.0,
)
```

IMU prim은 부모 아래 `NavigationImu`에 생성한다. 부모 기준 위치와 회전은
단위 변환(identity)이다. 부모 좌표계와 `base_link`가 일치하는 것이 확인되면
`imu_frame="base_link"`를 전달한다. 별도 프레임을 사용하면 기존 로봇별
TF 채널에 고정 TF가 필요하다. 분산은 각각 rad²/s² 및 m²/s⁴ 단위의 양수
3개를 전달한다.

Play 중 매 physics step 이후 `sensor.step(world.current_time)`을 호출한다.
센서는 physics 주기에 측정하고, 발행 상한은 기본 30 Hz이다.
IMU는 센서 timestamp, 휠은 현재 physics timestamp를 사용한다. 동일 epoch의
`/clock`과 `use_sim_time:=true`를 사용한다. world reset 직후 `sensor.reset()`을
호출한다. 리스폰 시 기존 객체를 `close()`하고 새 prim으로 다시 생성한다.
공용 ROS context 및 Kit 종료는 호출자가 담당한다.

| 상대 토픽 | 메시지 | 프레임 | QoS |
|---|---|---|---|
| imu | sensor_msgs/Imu | 검증한 IMU 프레임 | reliable, volatile, depth 20 |
| wheel_states | sensor_msgs/JointState | 관절 이름으로 식별 | reliable, volatile, depth 20 |

관절 position/velocity는 rad/rad/s이다. 별도 팔 JointState는 기존 토픽을
사용한다. IMU는 orientation unavailable 표식을 사용한다. EKF는 yaw rate만
융합하며 가속도 융합과 중력 제거는 비활성 상태를 유지한다.

`sensor_odom:=false`에서는 기존 GT 주행을 유지한다. `true`에서는 로봇별
실측 설정을 Wheel Odometry와 센서에 동일하게 전달한다. `wheel/odom`과
`imu`를 EKF에 연결하고 기존 GT odom/TF 발행 중복을 제거한다.
AMCL은 map→odom, EKF는 odom→base_link를 소유한다. GT 비교는 별도 토픽을
사용한다. 센서 모드 주행 허용 조건에는 양쪽 센서의 최근 유효한 메시지,
EKF 출력 및 TF를 포함한다. EKF 출력 단독으로 readiness를 판정하면 센서
단절 후 예측 출력이 계속될 수 있다. 초기화 오류나 스트림 단절 시 기존
주행 제어 경로에서 활성화 차단 또는 정지가 필요하다.

## 저장 장면에서 확인한 입력

`environment_setting_robot1_nav_05.usd`의 robot1은
`/World/robot1/chassis_link`에 Articulation Root와 RigidBody API가 함께
있다. 복제 로봇은 실제 복제 결과의 대응 경로를 사용한다. 기존 그래프
`Actuation.inputs:jointNames` 순서는 `front_left_wheel`,
`front_right_wheel`, `rear_left_wheel`, `rear_right_wheel`이다.
`wheel_kinematics_file`의 행 순서도 이 이름 순서에 맞춰야 한다. YAML의
행렬 값 12개는 ROS double 배열로 전달한다.

장면의 Wheel0–3 DotProduct `inputs:b`에 USD 값 또는 연결이 없다.
Isaac에서 그래프를 로드한 후 실제 값과 `/clock` epoch를 확인한다.
`chassis_link`와 ROS `base_link`의 좌표계 일치도 확인한다. 이 확인과
안전 게이트 연결 전까지 운영 센서 설정은 비어 있다.

Codex 2는 Kit에서 `isaacsim.sensors.physics` 확장을 활성화하고
`simulation_app.update()` 후 모듈을 가져온다. 물리 IMU에서 중력을 포함해
읽으며 EKF는 각속도 Z만 사용한다. 휠은 Articulation의 위치·속도와
사용 가능한 경우 projected joint effort를 발행한다. 속도는 관절 위치의
랩어라운드 차분을 거치지 않는다.

Clock rewind에서 센서와 Wheel Odometry는 재기준화한다. Jazzy 3.8.4
합성 실행에서는 `reset_on_time_jump: true`만 적용한 EKF가 낮아진
timestamp로 복귀하는 데 실패했다. 운영 reset/리스폰은 주행을 차단한
상태에서 해당 로봇 EKF를 재기동하고, AMCL/Nav2도 새 epoch 및 localization을
확인한 후 주행을 다시 허용한다. 센서의 `close()`는 physics를 멈춘 뒤 호출한다.
