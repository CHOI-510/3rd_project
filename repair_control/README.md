# repair_control · 관제

은정 · PC B. 작업 요청, 완료·취소, 소환, 재고 조정과 비상정지 서비스를 받는다. GUI·웹·CLI에는 `/control/status`를 발행하고 주행·팔·비전에 작업을 요청한다. [인터페이스](../docs/INTERFACES.md)

`allocator.py`는 로봇을 배정하고, `task_manager.py`, `scenario_fsm.py`는 작업 상태와 실행을 관리한다.
`inventory.py`, `events.py`는 재고와 알림 정책을 담당한다. `repair_database`는 관제가 전달한 내용을 저장한다.

```bash
ros2 launch repair_bringup pc_b.launch.py gui:=false
ros2 run repair_control cli status
ros2 run repair_control cli request part_A driver
ros2 run repair_control cli done T001  # 실제 반환된 작업 ID 사용
```

`db_path` 인자로 운영 DB 경로를 바꿀 수 있다. fake_all은 같은 관제를 fake 주행·팔·비전 및 별도 SQLite 파일과 실행한다.
기본 이동은 `reservations`다. `RmfBackend`는 실패를 반환하는 후속 작업이며 외부 `repair_rmf` 연동 예정이다. 장비 Action은 현재 관제 시나리오에 연결되어 있지 않다.

완료 기준은 배정·예약·실패·취소·정지 테스트, 운반 → 정비 완료 → 회수 → 성공 smoke, 이력 기록이다. [테스트](../docs/TESTING.md)
