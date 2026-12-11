# repair_equipment · 장비 Action

상엽 · PC A. 차량, 지게차, 리프트별 `EquipmentTask` fake 서버를 제공한다. 각 goal의 operation 및 target을 검사하고 실행 중 phase, 종료 시 success와 message를 반환한다.

```bash
ros2 launch repair_equipment fake_equipment.launch.py
ros2 action send_goal /vehicle/equipment_task repair_interfaces/action/EquipmentTask '{operation: enter, target: lift_1}' --feedback
```

1차 통합에서는 기본 비활성이다. fake는 물리 장비를 구동하지 않으며, real 서버와 관제 연결은 TODO다. 완료 기준과 세 장비의 호출 예시는 [장비 문서](../docs/EQUIPMENT.md)를 참고한다.
