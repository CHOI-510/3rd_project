# repair_equipment · 장비 Action

상엽 · PC A. 차량, 지게차, 리프트별 `EquipmentTask` fake 서버를 제공한다. 각 goal의 operation 및 target을 검사하고 실행 중 phase, 종료 시 success와 message를 반환한다.

```bash
ros2 launch repair_equipment fake_equipment.launch.py
ros2 action send_goal /vehicle/equipment_task repair_interfaces/action/EquipmentTask '{operation: enter, target: lift_1}' --feedback
```

1차 통합에서는 기본 비활성이다. fake는 물리 장비를 구동하지 않으며, real 서버와 관제 연결은 TODO다. 완료 기준과 세 장비의 호출 예시는 [장비 문서](../docs/EQUIPMENT.md)를 참고한다.

## Isaac Sim 차량 리프트 데모

Isaac Sim 5.1에서 `repair_equipment/repair_world_12.11.usd`를 열고 **Play**를 누르면 Sonata가 리프트 패드에 지지된 상태로 올라간다. **Stop → Play**로 반복할 수 있다. `LiftPrismaticJoint`의 Linear Drive Target Position은 0~0.45 m 범위에서 조정한다.

설정을 다시 적용하고 상승량을 검증하려면 같은 스테이지에서 Script Editor로 `carlift_test.py`를 실행한다. 검증 스크립트는 스테이지를 저장하고 시뮬레이션을 일시정지하며, 캐리어와 차량의 실제 상승량을 `/tmp/carlift_result.txt`에 기록한다.

스테이지와 함께 받은 `asset/` 및 타이어 에셋 폴더의 상대 위치를 유지한다. 리프트와 Sonata의 재현에 필요한 에셋은 포함되어 있다. 배경 소품인 작업대, 드럼통, 스크랩 컨테이너의 일부 원본 재질 파일은 제공본에 없어 해당 소품의 외형이 다를 수 있다.

## 1차 목표 (12/14) · 상엽

장비는 2차 후보로 standalone 유지. 1차에서 상엽님 범위는 `isaacpjt` 장면 · 에셋이다 → [isaacpjt](../isaacpjt/README.md) · [docs/MERGE.md 「1차」](../docs/MERGE.md)
