# repair_manipulator · 팔

지환 · PC A. `/robotN/pick_place`는 PICK(품목, Detect의 base frame pose) 또는 PLACE(품목, preset)를 받아 성공 여부를 반환한다. `config/presets.yaml`의 tray·bin·rack 관절각은 실제 모델 확정 후 채운다.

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
