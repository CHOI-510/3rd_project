# repair_manipulator · 팔

지환 · PC A. `/robotN/pick_place`는 PICK(품목, Detect의 base frame pose) 또는 PLACE(품목, preset)를 받아 성공 여부를 반환한다. `config/presets.yaml`의 tray·bin·rack 관절각은 실제 모델 확정 후 채운다.

```bash
ros2 launch repair_bringup robot.launch.py ns:=robot1 use_fake:=true
ros2 action send_goal /robot1/pick_place repair_interfaces/action/PickPlace '{mode: 1, item: part_A, preset: tray}'
# real 팔 서버 + fake 주행
ros2 launch repair_bringup pc_a.launch.py fake_nav:=true
```

fake는 동작 시간과 실패율을 흉내 낸다. real 서버는 액션과 preset 로딩까지 구현되어 있으며 pick/place는 실패를 반환하는 TODO다. IK, `joint_command`/ `joint_states` 연결, 파지·도달 판정과 취소 처리가 남아 있다. 완료 기준은 실제 pose 집기와 preset 놓기 및 실패·취소를 Isaac에서 확인하는 것이다.
