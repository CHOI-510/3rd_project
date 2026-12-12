# Issue #22 리프트 및 로봇 통합 검증

## 측정 결과

| 가설 | 실측 | 판정 |
|---|---|---|
| A. 물리 동작 | target 0.45 m에서 lift_1 약 0 m, lift_2 약 0.0016 m 이동 | 초기 구성의 물리 구동 저해 |
| B. 위치 조회 | 두 강체 PhysX 조회 성공, USD z와 일치. 리프트에는 articulation root 없음 | 이 재현에서 timeout 원인은 위치 폴백이 아니었다. 완료 판정은 두 PhysX 앵커의 조인트 축 투영으로 변경 |
| C. 스케일 | 원본·통합 stage 각각 1 m/unit, 두 강체 scale (1,1,1), 축 Z, limit 0–0.45 m | 이번 재현에서 불일치 없음 |
| D. 시간 | 1/240 s physics dt, 기준 실행 약 40 wall s 동안 15,352 step | 시뮬레이션 지연으로 인한 timeout 아님 |
| E. 접촉·드라이브 | lift_2 패드가 Car2에 접촉. lift_1 Sonata가 패드와 고정 본체에 접촉. 고정 본체 접촉 필터 후 기존 강성에서 q 약 0.407 m | Car2를 세션에서 비활성화하고, Sonata 고정 본체 접촉과 패드 접촉을 분리. 하중에서 기존 1 cm 오차를 달성하도록 강성과 움직임 속도 조정 |

![수정 전후 물리 측정](lift_comparison.png)

기준 상승 2건은 모두 timeout. 수정 후 단독·동시, 반복 상승·하강 및 정지 후 복구 9건은 `ok`. 차량은 약 0.445 m 상승했다. 정지 명령은 0.1385 m에서 `fail stopped`로 확인했다. 비교의 공통 조건은 GPU B, robot1, 두 리프트, DDS 138, 목표 0.45 m다. 테스트 명령은 수정 후에 하강·정지를 추가했다.

원본 USD의 조인트·drive·강체 설정은 직접 비교했다. 원본 단독 실행 계측은 PhysX tensor handle 초기화 오류로 유효한 승강 표본을 얻지 못했다. 통합 장면에서 실제 PhysX 위치·표준 ROS String 결과를 검증했다. headless 실행으로 화면 캡처는 없다.

## 로봇 복제

기본 구성은 robot2 추가 직후 리프트 없이 메모리 오류가 재현됐다. 손목 경로는 합성 USD에서 실제로 존재했고 Fabric에서는 경로 경고가 났다. clone 그래프의 스캔·odometry·cmd_vel 목적지는 robot2용 prim으로 확인했다. 인스턴스 해제, 그래프 초기 지연은 기본 렌더링 크래시를 해소하지 못했다.

Fabric Scene Delegate를 끈 진단에서는 12.02초 동안 두 odometry와 TF가 들어왔고 robot1과 robot2가 자기 cmd_vel에 반응했다. 두 scan은 수신되지 않았다. 이 실행에서는 clone Clock의 USD prim은 비활성이었지만 ROS에서 두 노드가 각각 발행했다. 진단 실행은 필수 5분 통합과 별개다.

## 재현

GPU PC에서 Isaac에만 별도 터미널을 사용한다. 기존 overlay가 다른 작업을 가리키면 새 overlay를 한 번 빌드한 뒤 각 ROS 터미널에서 같은 overlay를 source한다.

```bash
ROS_DOMAIN_ID=138 isaacpjt/repair_shop/run_isaac.sh --robots robot1
```

이 문서가 기록한 물리 및 DB 검증은 robot1에 해당한다. 별도 ROS 터미널부터 아래 환경을 적용한다. `setup_env.sh`를 썼다면 그 뒤에 DOMAIN을 export한다.

```bash
source /opt/ros/jazzy/setup.bash
source ~/3rd_project_ws/install/setup.bash
export ROS_DOMAIN_ID=138 RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export FASTRTPS_DEFAULT_PROFILES_FILE="$PWD/fastdds_whitelist.xml"
ros2 launch repair_bringup pc_a.launch.py robots:=robot1
ros2 launch repair_bringup pc_c.launch.py use_fake:=true
ros2 launch repair_equipment fake_equipment.launch.py real:=lift_1,lift_2
ros2 launch repair_bringup pc_b.launch.py robots:=robot1 gui:=false web:=true db_path:=/tmp/lift_test.db
ros2 run repair_control cli equip lift_1 raise
ros2 run repair_database db_report --db /tmp/lift_test.db
```

각 launch는 별도 터미널에서 실행한다. 장비 YAML에서 lift_1은 Sonata 탑재, lift_2는 Car2 placeholder 비활성화가 기준이다.

[기준 실행](run_001_baseline/report.md) · [수정 후 직접 제어](run_002_after_fix/report.md) · [관제·DB 검증](run_003_control_bridge/report.md) · [pytest](pytest.log)

### 로컬 물리 LiDAR 검증 구성

기본 RTX 렌더 경로에서 복제 충돌이 남아 있어, 별도 실행 옵션에서 USD
Scene Delegate와 기존 RTX 스캔 그래프 대신 실제 PhysX 충돌 장면의
평면 스캔을 사용했다. 기존 ROS 토픽 및 `laser` 프레임을 이용한다.
360개 빔, 0.15–20 m, 시뮬레이션 시간 기준 10 Hz이며 시각 재질 대신
충돌 지오메트리를 감지한다.

```bash
ROS_DOMAIN_ID=138 isaacpjt/repair_shop/run_isaac.sh \
  --headless --robots robot1,robot2 --physics-lidar
```

`spawn_from_config: true`인 테스트 worktree를 사용한다. robot1의 scan과
robot2의 scan이 발행된 뒤 PC A와 B의 `robots:=robot1,robot2`를 실행한다.
기본 RTX 모드는 같은 문제를 재현했으므로 이 명령에 물리 LiDAR 옵션을
포함한다.

두 로봇 통합 검증은 사용자 요청에 따라 **272.0초**에서 종료했다.
이 구간에 로봇별 scan은 각각 **2,067건** 수신했다. ROS 명령은 두 로봇의
독립 주행과 팔 pick으로 검증했고, 관제 경유 실제 리프트 승강과 정지,
복구 결과는 DB에서 SUCCESS 5건 및 STOPPED 1건을 확인했다.

robot2 Nav2 lifecycle 활성화와 동시 MoveTo는 남아 있다. Fake smoke는
운반 단계에서 실패했다. GUI/Web 직접 조작은 수행하지 않았다.

[두 로봇 Run 보고서](run_004_dual_physics_scan/report.md) · [센서 그래프](run_004_dual_physics_scan/figures/measurements.png)

### 사용자 재시험 (Run 005, 2026-12-12)

병합 후 사용자 GPU B에서 수행한 별도 수동 재시험은 [Run 005 보고서](run_005_user_retest/report.md)와 [측정 원자료](run_005_user_retest/measurements.csv)에 보존했다. 두 Bridge 모두 준비 로그와 `phase raise`/결과 토픽 응답을 보였으나, lift_1/2 모두 `fail timeout`이었다. `fail busy`는 raise 종료 전에 lower를 보낸 순서에서 관측됐다. 사용자는 Play 직후 차량이 천장 쪽으로 튀었다고 보고했으나 USD 경로 및 물리 텔레메트리가 없어 원인은 특정할 수 없다. 이는 기존 성공 Run 002/003과 별도 환경에서의 실패 재현으로 보존하며, 기존 데이터를 덮어쓰지 않는다. 성공한 물리 승강 여부는 사용자 환경에서 아직 재확인이 필요하다.
