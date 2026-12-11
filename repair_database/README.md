# repair_database · SQLite 저장과 통계

은정 · PC B. ament_python 패키지로 관제와 같은 프로세스에서 `RepairDB`를 사용한다. 의존 라이브러리는 Python 표준 `sqlite3`다. 입력은 초기 재고 설정, 관제의 수량·작업·단계·이벤트, 조회 조건이다. 출력은 저장 결과, 복원 데이터, 집계, CSV다.

```bash
ros2 run repair_database db_report
ros2 run repair_database db_report --db /tmp/repair_fake.db -n 10 --csv /tmp/repair-report
ros2 run repair_control db_report --db /tmp/repair_fake.db
```

운영 기본값은 `~/.ros/repair.db`, fake 기본값은 `/tmp/repair_fake.db`다. 기존 DB 파일과 Python import `repair_control.db`도 호환한다.
완료 기준은 기존 스키마에서 재고·순번 복원, WAL 및 이력 검증, 양쪽 CLI와 CSV 조회다. `./test.sh`로 DB 단위 테스트와 관제 통합 테스트를 실행한다. 트랜잭션과 중단 후 복구의 현재 범위는 [저장 구조](../docs/DATABASE.md)를 참고한다.

장비 명령 이력은 `equipment_log` 테이블 (장비 · 명령 · 대상 · SUCCESS/FAILED/STOPPED · 소요시간) · 리포트 [장비] 절 · CSV `equipment.csv`.
