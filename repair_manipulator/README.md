# repair_manipulator · 팔

지환 · PC A. `/robotN/pick_place`는 PICK(품목, Detect의 base frame pose) 또는 PLACE(품목, preset)를 받아 성공 여부를 반환한다. `config/presets.yaml` 은 예전 관절각 방식 자리 (지금 bridge 방식에선 안 씀 · 놓을 곳은 Isaac `sim_config.yaml` 의 `place_targets`).

```bash
ros2 launch repair_bringup robot.launch.py ns:=robot1 use_fake:=true
ros2 action send_goal /robot1/pick_place repair_interfaces/action/PickPlace '{mode: 1, item: part_A, preset: tray}'
# real 팔 서버 + fake 주행
ros2 launch repair_bringup pc_a.launch.py fake_nav:=true
```

fake는 동작 시간과 실패율을 흉내 낸다. real 서버(0.5차)는 **Isaac bridge** 다: PickPlace 를 받아 `/robotN/arm_cmd` 로 `"<id> pick <item>"` / `"<id> place <preset>"` 를 보내고 `/robotN/arm_result` 의 `"<id> ok"` 를 기다린다 (형식: [인터페이스 문서](../docs/INTERFACES.md)). 팔 동작 자체는 Isaac 의 `isaacpjt/repair_shop/arm_link.py` 가 실행한다.

```bash
# Isaac 없이 bridge 만 확인
ros2 run repair_manipulator pick_place_server --ros-args -r __ns:=/robot1
ros2 topic echo /robot1/arm_cmd
ros2 action send_goal /robot1/pick_place repair_interfaces/action/PickPlace '{mode: 0, item: driver}'
ros2 topic pub --once /robot1/arm_result std_msgs/String '{data: "1 ok"}'
```

1차 이후(지환): IK → `joint_command` / `joint_states` 방식으로 바꿀 때는 `pick_place_server.py` 의 `_send()` 자리만 바뀌고 액션은 그대로다. 완료 기준은 실제 집기·놓기와 실패·취소를 Isaac에서 확인하는 것이다.

## 1차 목표 (12/14) · 지환

팔은 Isaac 쪽 코드(`isaacpjt/repair_shop/arm_link.py` · `arm_motion.py` · `sim_config.yaml` 의 `grasp_mode` · `arm` · `items` · `place_targets`)까지 지환 담당이다. 0.5차의 `arm_motion.py` 는 상엽님이 그리퍼 테스트 겸 대신 채운 것이라 자유롭게 고친다.

- [ ] 소환(`attach` · teleport) → **실제 파지** (`grasp_mode: physics`) · 장면 속 실제 물체 위치에서 집기
- [ ] 놓기를 로봇 기준 offset → 장면 prim (lift_1 트레이 · 공구정리대 · 폐기물 저장소) 기준으로
- [ ] Detect 좌표(`robotN/base_link`)를 팔까지 넘기기 — 지금 `arm_cmd` 는 `"<id> pick <item>"` 라 좌표가 없다. 형식을 바꾸면 [INTERFACES](../docs/INTERFACES.md) 수정 · 은정 리뷰
- [ ] Isaac 재시작 시 `arm_cmd` id 대응 · `_HOME` 자세를 라이다 위로 (우현님 라이다 필터와 같이)
- [ ] 완료 기준: 집 PC 에서 robot1 진짜 주행 + 진짜 팔 + 진짜 비전 + 관제로 `driver` → `part_A` 한 사이클 SUCCESS

실행 순서 · 다른 파트 할 일: [docs/MERGE.md 「1차」](../docs/MERGE.md)

## 1차 이후 · MoveIt · 강화학습 · 협동

[로드맵 「팔」](../docs/ROADMAP.md#팔--moveit--강화학습--협동): [mobile_manipulator_set](https://github.com/CHOI-510/mobile_manipulator_set) 의 MoveIt 설정(같은 로봇)을 `topic_based_ros2_control` 로 Isaac 에 연결 → `pick_place_server.py` 의 `_send()` 자리만 MoveIt 호출로 교체. robot1 먼저.
