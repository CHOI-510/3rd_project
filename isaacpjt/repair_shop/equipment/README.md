> **12/12 이후 이 폴더는 초안 기록.** 실제 계약 · 구현은 [docs/EQUIPMENT.md](../../../docs/EQUIPMENT.md) · `equipment_link.py` · `lift_setup.py` · `repair_common/config/equipment.yaml`.

# Optional equipment (Isaac owner)

Not loaded by run_sim.py yet. Fill equipment.yaml after inspecting USD joints.
Use standard ROS messages only; do not import repair_interfaces in Isaac Python.
Vehicle and forklift: share route-following logic where possible, but use separate
front/rear steering kinematics and calibrated wheel/steering joints.
Lift: drive actual prismatic/linked joints; verify vehicle support/contact.
Suggested low-level contract (draft): /vehicle/joint_command, /forklift/joint_command,
/vehicle_lift/joint_command (sensor_msgs/JointState), corresponding joint_states;
vehicle and forklift odom (nav_msgs/Odometry). Joint targets and units must be
agreed before implementation. No teleporting or simulated success in real mode.
Implement spawn/graph hooks only after standalone movement is verified.

## 실행과 인수 기준

상엽 · PC A. `equipment.yaml`의 세 장비는 `enabled: false`이며 USD·조인트·경로·높이는 실제 에셋을 확인한 뒤 입력한다. `run_sim.py`에서 이 설정을 아직 읽지 않는다.

```bash
ros2 launch repair_equipment fake_equipment.launch.py
ros2 action send_goal /vehicle_lift/equipment_task repair_interfaces/action/EquipmentTask '{operation: raise, target: raised}'
```

위 명령은 ROS 쪽 터미널에서 독립 fake를 점검한다. 1차 통합에서 장비는 기본 비활성이다. 실제 통합 전에는 에셋별 주행·승강, 상태와 목표 일치, 취소·정지 및 실패 반환을 확인한다. [장비 Action 및 통합 기준](../../../docs/EQUIPMENT.md)
