# repair_shop · 정비소 장면

상엽 · PC A GPU. `run_sim.py`가 Isaac 앱과 ROS 2 Bridge 확장을 열고 `sim_config.yaml`을 읽어 `spawn.py`로 World 생성, `graphs.py`로 로봇별 그래프 생성을 요청한다. ROS 쪽 `setup_env.sh`를 source한 터미널과 분리한다.

```bash
cd ~/3rd_project_ws/src/repair_project
~/isaacsim/python.sh isaacpjt/repair_shop/run_sim.py
```

에셋은 팀 공유본을 `assets/`에 두고 경로를 `sim_config.yaml`과 맞춘다. 환경과 로봇·품목 USD 로딩, 스폰과 표준 그래프 연결은 TODO다. 로봇 ID와 좌표는 `repair_common/config`와 맞춘다. 예정 입출력은 [Isaac 브리지 계약](../../docs/INTERFACES.md)에 있다. 완료 기준은 네 로봇의 스폰과 센서 출력, 구동 명령에 대한 실제 Isaac 상태 변화다. [별도 장비 설정](equipment/README.md)
