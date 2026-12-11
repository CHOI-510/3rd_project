# repair_navigation · 주행

우현 · PC A. `/robotN/move_to`가 map 기준 x·y(m)와 yaw(rad)를 받아 성공 여부를 반환한다. real 서버는 목표를 `/robotN/navigate_to_pose`로 전달하고 Nav2 결과와 취소를 반영한다. fake 서버는 Isaac과 Nav2 없이 동작한다.

```bash
ros2 launch repair_bringup robot.launch.py ns:=robot1 use_fake:=true
ros2 action send_goal /robot1/move_to repair_interfaces/action/MoveTo '{x: 0.0, y: 3.0, yaw: 1.57}'
# 실제 주행 서버 + fake 팔. Nav2는 별도 구동
ros2 launch repair_bringup pc_a.launch.py fake_manip:=true
```

TODO는 [Nav2 맵·파라미터](params/README.md), 다중 로봇 bringup, TF·AMCL, 정차 보정이다. 실제 완료 기준은 각 namespace에서 목표 도달·실패·취소가 반환되고 `amcl_pose`가 상태판에 반영되는 것이다. 외부 `repair_rmf`의 fleet adapter도 이 MoveTo를 사용할 예정이다.
