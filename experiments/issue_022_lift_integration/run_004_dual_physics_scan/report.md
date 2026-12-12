# run_004_dual_physics_scan

두 로봇과 리프트 두 대를 표준 Isaac 진입점, PhysX LiDAR 옵션 및
동일한 ROS_DOMAIN_ID=138에서 검증했다. 사용자 요청으로 종료했다.
마지막 연속 관측은 wall 272.00초,
시뮬레이션 시각 206.76초였다.

| 지표 | robot1 | robot2 |
|---|---:|---:|
| scan 수신 | 2067 | 2067 |
| odom 수신 | 12383 | 12382 |
| TF 수신 | 13956 | 16006 |
| 독립 팔 pick | dual-robot1-pick ok | dual-robot2-pick ok |

수신한 클록은 12384건이었다. 메시지 GID는 Jazzy의
이 실행에서 제공되지 않아 발행자 식별 판정은 보류했다. 양쪽 직진 응답은
로봇별 odometry에서 약 0.335 m와 0.311 m였다. 장비 DB에는 SUCCESS
5건과 STOPPED 1건이 저장됐고 lift_1·lift_2 최종 상승 q는 각각
0.4451 m와 0.4438 m였다. 최고 VRAM 사용량은 3009 MiB였다.

robot2 Nav2 lifecycle의 초기 기동과 수동 reset/startup 호출이 실패했다.
동시 MoveTo, 기본 RTX 경로 및 5분 기준은 완료 처리하지 않았다.

[센서 CSV](measurements.csv) · [DB CSV](db_equipment.csv) · [원본 로그 위치](metadata.json)
