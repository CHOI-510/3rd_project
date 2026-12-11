# repair_vision · 인식

지환 · PC C. 로봇 4대가 공용으로 쓰는 `/vision/detect`에 로봇 ID와 품목을 보내면 성공 여부와 `robotN/base_link` 기준 PoseStamped를 반환한다.

```bash
ros2 launch repair_bringup pc_c.launch.py use_fake:=true
ros2 service call /vision/detect repair_interfaces/srv/Detect '{robot_id: robot1, item: part_A}'
# real 서비스 scaffold
ros2 launch repair_bringup pc_c.launch.py
```

fake는 고정 좌표를 제공한다. real은 서비스까지만 열고 실패를 반환한다. 손목 RGB-D와 camera_info 동기화, YOLO, 깊이 역투영, TF 변환을 구현해야 한다. 모델 예정 경로는 `repair_vision/models/best.pt`이며 팀 공유본을 사용한다. 완료 기준은 로봇별 정상 좌표, 미검출과 프레임 실패 처리, 팔 픽 위치 검증이다.
