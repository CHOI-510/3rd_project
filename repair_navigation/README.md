# repair_navigation · 주행

`/robotN/move_to`는 map 기준 x·y(m)와 yaw(rad)를 받는다. 실제 서버는
Nav2 접근이 성공하면 TF와 필터 odometry를 확인하며 마지막 정차를 보정한다.
위치·자세가 정차 범위에 들어오고 저속 상태를 1초 유지한 뒤 성공을 반환한다.
보정 명령은 Nav2 velocity smoother와 collision monitor를 거친다.
보정 제한시간 초과, 측위 신호 단절, 취소 시 정지 명령을 보내고 액션을 종료한다.

```bash
ros2 launch repair_bringup robot.launch.py ns:=robot1 fake_nav:=false fake_manip:=true
ros2 action send_goal /robot1/move_to repair_interfaces/action/MoveTo '{x: -15.5, y: -7.7, yaw: 1.570796}'
```

Isaac은 `odom`과 레이저 정적 TF를 발행한다. EKF는
`odometry/filtered`와 `odom → base_link`를 발행하고, AMCL은
`map → odom`과 관제용 `amcl_pose`를 발행한다. 세 TF 프레임에 로봇 이름
접두사를 붙이지 않는다. 정차 보정은 기본으로 TF를 사용하며
launch에 `scan_refine:=true`를 주면 선택형 LiDAR 지도 정합을 사용한다.

`ground_truth_localization`은 별도 비교용 실행 파일이다. 월드 기준
`ground_truth/odom`을 공급하고 AMCL의 map TF 및 자세 발행을 중단한 비교
실행에서만 사용한다. 기본 통합 launch는 AMCL을 사용한다.

## 1차 목표 (12/14) · 우현

- [ ] robot1 · robot2 namespace Nav2 · `pc_a.launch.py robots:=robot1,robot2`. AMCL 초기 위치는 `robot.launch.py` 가 로봇마다 충전소(`charge_A~D`)로 넣어 준다 (예전엔 nav2_params 하나라 전부 charge_A) → 복제 로봇 측위 확인
- [ ] robot1 · robot2 **동시 주행** · 서로 회피 (장소 겹침은 관제 `reservations` 가 막고, 통로 회피는 Nav2)
- [ ] `locations.yaml` 의 `stock` · `waste` · `*_wait` 실제 좌표 (지금 임시값) → `./test.sh`
- [ ] 작업장 **대기 칸** `lift_1_park_1` · `lift_1_park_2` 실제 좌표 (지금 임시값 · 트레이 옆 · 통로 안 막게 · 회수하러 트레이로 갈 때 다른 로봇과 안 엉키게)
- [ ] 라이다 자기 팔 필터 → collision_monitor 재활성 (0.5차 임시로 끔)
- [ ] 작업장 출발 버벅임 · tool_rack 정차 거리
- [ ] (상엽님과) 차량 동선 · 지게차 구역 실제 좌표 → `locations.yaml` 의 `zones.*.rect` · 동선을 가로질러 가는 장소는 `places` 에. 충전소 · `*_wait` 는 구역 밖
- [ ] 완료 기준: `fake_manip:=true` 로 robot1 · robot2 가 stock / tool_rack → lift_1_tray → 충전소 동시 MoveTo 성공

실행 순서 · 다른 파트 할 일: [docs/MERGE.md 「1차」](../docs/MERGE.md)

## 1차 이후 · 주행 비전 · RMF

정밀 주차(트레이 앞 마커 · 마지막 30 cm 보정)와 카메라 장애물은 [로드맵 「비전」](../docs/ROADMAP.md#비전--셋으로-나눔). 2차: 관제가 잠근 동선 구역을 **Nav2 Keepout Filter** 마스크로 받아 경로가 구역을 피하게 ([장비 · 동선 잠금](../docs/EQUIPMENT.md#동선-잠금-차량--지게차)).
Open-RMF 는 fleet adapter 가 `/robotN/move_to` 를 그대로 부르므로 이 패키지 변경은 없음.
