# repair_gui · 관리자 GUI

은정 · PC B. PyQt5 관리자 화면이다. `/control/status`로 로봇, 작업, 재고, 장소, 이벤트를 표시하고 관제 서비스로 작업 요청·완료·취소, 재고 조정, 소환 및 비상정지를 전달한다.

```bash
ros2 launch repair_bringup pc_b.launch.py
# 이미 관제를 실행했으면 GUI만 실행
ros2 run repair_gui worker_gui
# 단일 PC에서 fake 전체 실행
ros2 launch repair_bringup fake_all.launch.py
```

fake와 real은 같은 관제 상태 메시지를 사용한다. 완료 기준은 요청 수락, 상태·이벤트 갱신, 완료·취소 확인이다. GUI 표시와 조작은 [통합 절차](../docs/MERGE.md)에서 수동 검증한다.
