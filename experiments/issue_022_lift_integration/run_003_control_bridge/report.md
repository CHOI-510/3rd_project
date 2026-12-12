# run_003_control_bridge

실제 Isaac과 Equipment Bridge, 관제 및 Fake Vision을 GPU B의 독립 ROS overlay에서 실행했다. `EquipmentCommand`를 직접 호출하고 `/control/status`, Isaac String 응답 및 SQLite를 확인했다.

| 리프트 | 명령 | DB | 소요 시간 [s] |
|---|---|---|---:|
| lift_1 | raise | SUCCESS | 3.657 |
| lift_1 | lower | SUCCESS | 3.332 |
| lift_2 | raise | SUCCESS | 3.594 |
| lift_2 | lower | SUCCESS | 2.490 |
| lift_1 | raise 중 stop | STOPPED | 1.044 |
| lift_1 | lower로 복구 | SUCCESS | 0.923 |

Isaac 위치는 각각 0.4451 m, 0.4438 m였고 정지 목표 0.1974 m 부근에서 0.1925 m로 안정화됐다. 장비 상태에 BUSY → IDLE·raised/lowered·stop 후 unknown 전이가 나타났다. 브라우저/GUI 조작은 미검증이다.

[DB CSV](db_equipment.csv) · [상태 CSV](status.csv) · [서비스 재현 코드](verify_integration.py) · [원본 로그 위치](metadata.json)
