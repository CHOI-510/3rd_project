# repair_common · 공통 이름과 설정

은정 · PC A/B/C 공통 라이브러리. `names.py`는 절대/상대 ROS 이름, 품목 ID, base frame 생성 규칙을 제공한다. `config_loader.py`는 YAML을 읽어 Python dict 또는 장소의 x·y·yaw를 반환한다.

| 설정 | 소비자와 역할 |
|---|---|
| `locations.yaml` | 관제·화면. 장소, 대기 지점, 작업장, 품목 연계 |
| `robots.yaml` | 관제·화면·PC A launch. 로봇 네임스페이스, 충전 위치, 배터리 설정 |
| `inventory.yaml` | DB 초기값. 품목 수량·위치·최소치. 운영 수량은 SQLite에 저장 |

기본 경로는 설치된 `share/repair_common/config`다. `REPAIR_CONFIG_DIR`로 소스나 시험용 설정을 지정할 수 있다. fake와 real에서 동일한 ID를 사용한다. 장비 설정은 [Isaac 장비 폴더](../isaacpjt/repair_shop/equipment/README.md)에 있다.

```bash
cd ~/3rd_project_ws/src/repair_project
./test.sh
```

상엽·우현과 실제 시뮬레이터 좌표와 TF 규칙을 맞춘다. YAML 참조와 품목 ID 검사를 통과하고, 실제 좌표는 Nav2·Isaac에서도 확인한다.
