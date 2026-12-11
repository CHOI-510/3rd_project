# 테스트와 완료 기준

## ROS 빌드 전

```bash
cd ~/3rd_project_ws/src/repair_project
./test.sh
```

관제 배정·재고·시나리오·실패·정지, SQLite 재시작·통계·이벤트·WAL, YAML 일관성을 검사한다. ROS 인터페이스 빌드 전에는 관제 테스트에서 메시지 stub을 사용한다.

## 전체 빌드와 smoke

```bash
cd ~/3rd_project_ws
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install
source install/setup.bash
cd src/repair_project
./test.sh --smoke
```

한 PC 실행 시 `source ~/3rd_project_ws/src/repair_project/setup_env.sh b local`로 빌드와 환경 설정을 함께 할 수 있다. smoke는 `fake_all`을 GUI 없이 띄우고 자동 CLI로 작업 요청 → `ASSISTING` → 정비 완료 → `SUCCESS`를 확인한다. `/tmp/repair_smoke_launch.log`에서 launch 로그를 확인한다. smoke는 기본 fake DB를 초기화한다. 기존 fake launch를 종료하고 기록을 보존하려면 별도 디렉터리를 사용한다.

```bash
smoke_dir=$(mktemp -d)
REPAIR_SMOKE_DIR="$smoke_dir" ./test.sh --smoke
ros2 run repair_database db_report --db "$smoke_dir/repair_fake.db"
```

```bash
ros2 run repair_database db_report --db /tmp/repair_fake.db
ros2 run repair_control db_report --db /tmp/repair_fake.db
```

양쪽 명령이 같은 통계를 출력하고, `--csv`가 이력 파일 세 개를 생성하는지 확인한다. `reset_db:=false`로 fake를 재시작하면 기존 재고와 새 작업 순번을 이어서 확인할 수 있다.

## 통합 완료 기준

- [ ] 변경한 YAML이 유효하고 세 PC의 인터페이스와 commit ID가 일치한다.
- [ ] fake smoke 완료 후 실제 기능을 하나씩 교체한다. 주행은 Nav2의 도착·실패·취소, 비전은 base frame 좌표, 팔은 실제 집기·놓기 동작을 확인한다.
- [ ] PC B에서 GUI와 작업자 웹이 동일한 관제 상태를 보여 주고 원하는 작업장 요청·완료가 반영된다.
- [ ] 장비는 별도 launch에서 명령·피드백·결과·취소·중복 거부를 확인한다. 첫 통합의 기본 실행에서는 장비 서버가 올라오지 않는다.

[PC별 통합 절차](MERGE.md) · [장비 검증 명령](EQUIPMENT.md)
