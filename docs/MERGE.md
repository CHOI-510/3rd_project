# 통합 절차 (12/11 0.5차 · 12/14 1차 · 12/15 2차)

## 0.5차 (12/11) · robot1 한 대

시나리오: GUI 에서 드라이버 요청 → 공구정리대에서 집어 작업장 트레이에 놓고 복귀 → 정비 완료 → 트레이에서 집어 공구정리대에 놓고 복귀.
관제 코드는 그대로 쓰고, 비전은 fake, 팔은 Isaac bridge.

```bash
# PC A · Isaac 터미널
isaac_ros && cd ~/3rd_project_ws/src/repair_project && isaac_python isaacpjt/repair_shop/run_sim.py
# PC A · ROS 터미널 (안 되는 쪽은 fake_nav:=true / fake_manip:=true)
ros2 launch repair_bringup robot.launch.py ns:=robot1
# PC B
ros2 launch repair_bringup pc_c.launch.py use_fake:=true
ros2 launch repair_bringup pc_b.launch.py
```

오늘만 로컬로 `robots.yaml` 에서 robot2~4 를 주석 처리하고 `drain_moving` 을 낮춘다 (회수 단계 재배정 때 배터리 기준 미달 방지). 커밋하지 않는다.


1차 통합의 이동은 기본 `reservations`를 사용한다. 장비 3종은 기본 비활성이다. 외부 `repair_rmf`는 후속 작업이다.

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
