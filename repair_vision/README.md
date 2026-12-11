# repair_vision · 인식

지환 · PC C. 로봇 4대가 공용으로 쓰는 `/vision/detect`에 로봇 ID와 품목을 보내면 성공 여부와 `robotN/base_link` 기준 PoseStamped를 반환한다.

```bash
ros2 launch repair_bringup pc_c.launch.py use_fake:=true
ros2 service call /vision/detect repair_interfaces/srv/Detect '{robot_id: robot1, item: part_A}'
# real 서비스 scaffold
ros2 launch repair_bringup pc_c.launch.py
```

fake는 고정 좌표를 제공한다. real은 서비스까지만 열고 실패를 반환한다. 손목 RGB-D와 camera_info 동기화, YOLO, 깊이 역투영, TF 변환을 구현해야 한다. 모델 예정 경로는 `repair_vision/models/best.pt`이며 팀 공유본을 사용한다. 완료 기준은 로봇별 정상 좌표, 미검출과 프레임 실패 처리, 팔 픽 위치 검증이다.

## 1차 목표 (12/14) · 지환

- [ ] Isaac 손목 D455 → `/robotN/wrist_cam/{rgb,depth,camera_info}` 발행 그래프 (지금 장면의 `Robot1ROS2` 에는 라이다 · odom · cmd_vel 만 있다). 복제 로봇에도 robotN 으로 붙게 (`clone_spawn.py` 가 그래프 안 `robot1` 문자열을 바꿔 준다)
- [ ] `detect_server.py` 진짜 구현: 스냅샷 1세트 → 검출 (YOLO 또는 시뮬용 간단 방식) → 깊이 역투영 → `robotN/base_link` PoseStamped · 미검출이면 `success: false`
- [ ] 대상 품목: `part_A` · `driver` · `waste` (장면 물체는 상엽님 배치)
- [ ] 완료 기준: 4대 중 아무 로봇 ID 로 호출해도 그 로봇 카메라 기준 좌표가 나오고, 그 좌표로 팔이 집는다

실행 순서 · 다른 파트 할 일: [docs/MERGE.md 「1차」](../docs/MERGE.md)

## 비전 셋으로 나누기 (1차 이후)

팔 비전(이 패키지 · `/vision/detect`) · 주행 비전(회피 · 정밀 주차 · move_to_server 안) · 관제 비전(CCTV 감시 · `/control/vision_events`). 입력 · 출력 · 담당은 [로드맵 「비전」](../docs/ROADMAP.md#비전--셋으로-나눔). 학습 데이터는 Isaac Replicator 로 자동 생성.
