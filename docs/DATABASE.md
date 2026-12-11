# SQLite 저장과 리포트

은정 · PC B. `repair_control`이 `repair_database.db.RepairDB`를 같은 프로세스에서 호출한다. DB 패키지는 SQLite 표준 라이브러리를 사용하며 별도 ROS 노드나 서버가 필요 없다.

| 실행 | DB 파일 | 동작 |
|---|---|---|
| `control_node`, `pc_b.launch.py` | `~/.ros/repair.db` | 기존 파일 및 스키마 사용. 노드 파라미터 또는 launch 인자 `db_path`로 변경 가능 |
| `fake_all.launch.py` | `/tmp/repair_fake.db` | 기본 실행 시 DB 및 WAL/SHM 초기화. `reset_db:=false`로 이어서 사용, `db_path`로 시험 파일 지정 |
| 단위 테스트 | pytest 임시 파일 또는 `:memory:` | 기존 관제 기록을 사용하지 않고 검증 |

## 테이블과 복원

| 테이블 | 키와 필드 |
|---|---|
| `inventory` | `item` PK, `location`, `count`, `min_count`, `updated_at` |
| `tasks` | `task_id` PK, `seq`, `workplace`, `items`, `robots`, `state`, `requested_at`, `assisting_at`, `finished_at`, `note` |
| `task_steps` | `id` PK, `task_id`, `robot_id`, `step`, `ok`, `started_at`, `ended_at` |
| `events` | `id` PK, `ts`, `level`, `robot_id`, `task_id`, `message` |
| `equipment_log` | `id` PK, `equipment_id`, `operation`, `target`, `result`(SUCCESS · FAILED · STOPPED), `message`, `started_at`, `ended_at` |

- 초기 실행 또는 새 품목 추가 시 `inventory.yaml`이 수량을 채운다. 기존 품목의 수량은 유지하며 위치와 최소 수량은 YAML 값으로 갱신한다.
- 관제는 `MAX(seq) + 1`로 다음 작업 번호를 설정하고 최근 이벤트를 불러온다. 진행 중 작업의 FSM 재개는 구현되어 있지 않다.
- 파일 연결은 WAL을 사용한다. Python 연결 하나를 `threading.Lock`으로 보호하고 개별 SQL을 autocommit한다. 재고 변경과 작업 등록의 단일 트랜잭션, 중단 후 복구, 외래 키는 향후 개선 범위다.
- 재고 소모·조정, 작업 상태 및 알림 판단은 관제에 있다. DB는 해당 결과를 저장한다.

## 조회

```bash
ros2 run repair_database db_report
ros2 run repair_database db_report --db /tmp/repair_fake.db -n 10 --csv /tmp/repair-report
ros2 run repair_control db_report --db /tmp/repair_fake.db
```

CSV는 `tasks.csv`, `steps.csv`, `events.csv`, `equipment.csv`를 생성한다. 리포트의 [장비] 절은 장비·명령별 횟수, 성공, 평균 소요(성공만)다. 성공률은 성공/(성공+실패)다. 전체 소요 평균은 성공 작업, 운반 평균은 종료 시각과 정비 시작 시각이 있는 작업을 기준으로 한다. 실패 단계 집계는 `task_steps.ok=0`을 기준으로 한다.

기존 Python import `repair_control.db`와 `repair_control.db_report`는 호환 경로다. 기존 DB를 초기화해야 하는 경우 먼저 관제와 리포트를 종료하고 DB 및 남은 WAL/SHM을 함께 백업한다. [재시작 및 조회 검증](TESTING.md)
