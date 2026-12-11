# isaacpjt · Isaac Sim

상엽 · PC A GPU. `COLCON_IGNORE`가 적용된 별도 Isaac 런타임 영역이다. ROS 2 Jazzy 워크스페이스와 별도 터미널에서 Isaac Python으로 실행한다.

```bash
cd ~/3rd_project_ws/src/repair_project
~/isaacsim/python.sh isaacpjt/repair_shop/run_sim.py  # 설치 위치에 맞게 python.sh 경로 변경
```

`repair_shop`이 장면 설정과 스폰·브리지 접점을 관리한다. 현재 환경·로봇·품목 스폰과 OmniGraph는 TODO다. fake_all은 이 런타임 없이 실행된다. 실제 완료 기준은 로봇별 표준 토픽의 발행과 구독, 센서와 관절 명령의 장면 반영이다. [정비소 실행 및 에셋](repair_shop/README.md)
