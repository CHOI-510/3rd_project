# Optional equipment — integration 2 candidate

Owner: Isaac/environment. Navigation owner remains focused on robot1~4 Nav2.
No changes to existing FSM, allocation, DB, RMF or default launch. Equipment is
not a member of robots.yaml. First integration can ignore all these endpoints.

## Action contract (draft)

repair_interfaces/action/EquipmentTask: operation, target -> success, message;
feedback phase. One active action per device. target is a named preset/route/item,
not arbitrary raw coordinates. Actual allowed targets must be validated by real server.

| Endpoint | Operations | Example target |
|---|---|---|
| /vehicle/equipment_task | enter, exit | lift_1, exit_gate |
| /forklift/equipment_task | retrieve, return | tire |
| /vehicle_lift/equipment_task | raise, lower | raised, lowered |

Fake endpoints only, independent of fake_all. After rebuilding interfaces:

```bash
ros2 launch repair_equipment fake_equipment.launch.py
ros2 action send_goal /vehicle/equipment_task repair_interfaces/action/EquipmentTask "{operation: enter, target: lift_1}" --feedback
ros2 action send_goal /forklift/equipment_task repair_interfaces/action/EquipmentTask "{operation: retrieve, target: tire}" --feedback
ros2 action send_goal /vehicle_lift/equipment_task repair_interfaces/action/EquipmentTask "{operation: raise, target: raised}" --feedback
```

Fake target IDs are illustrative and not registered inventory/location names.
Fake success must never be treated as a physical result. Real action servers are
not implemented. Future server must enforce timeout, cancel/stop and feedback,
verify actual pose/joint state and load release before returning success.

## Acceptance gates

1. Vehicle: actual wheel/steering motion, enter/park/exit with final pose feedback.
2. Forklift: move and steer, raise/lower fork, pick pallet, deliver and release.
3. Lift: raise/lower supported vehicle, limits and stop, verify actual height.
4. Standard ROS2 joint command/state and odometry bridge; no custom messages in Isaac.
5. Only after standalone validation: real ROS action wrapper, Process Manager integration.

## Integration boundary

No separate Nav2 or RMF fleet in v1. Separate forklift aisle; reserve shared handoff
and vehicle crossing zones before motion. Do not release reservation until equipment
is clear; pause/stop on failure. Lift movement only after vehicle positioned and
zone clear; keep other robots out until confirmed stable. No automatic RMF protection
for unregistered equipment. Connect equipment stop to global estop before enabling
real operation. This is simulation logic, not industrial safety certification.

Do not add equipment to default PC A/fake_all launch until interface freeze and team
review. Existing RMF move backend remains unchanged. USD files shared externally.

## 담당과 PC 배치

상엽이 PC A에서 Isaac 에셋·표준 브리지 및 실제 장비 서버를 준비한다. 은정은 장비의 standalone 검증과 팀 리뷰 이후 관제 Action client 및 정지 연계를 검토한다. 1차 통합은 장비 기본 비활성으로 진행한다. `pc_a`와 `fake_all`은 장비 서버를 실행하지 않는다.

fake 서버는 장비별 operation 집합과 비어 있지 않은 target을 검사한다. 장비별 동시 실행은 한 건이며 취소를 수락하면 `FAKE_CANCELED`를 반환한다. 완료 기준은 세 namespace에서 결과와 `FAKE_RUNNING` 피드백 확인, 진행 중 취소, 잘못된 operation·빈 target·중복 goal 거부다. [장비 서버 실행](../repair_equipment/README.md) · [Isaac 장비 설정](../isaacpjt/repair_shop/equipment/README.md)
