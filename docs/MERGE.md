# 통합 절차 (12/14 1차 · 12/15 2차)

하나씩 붙이고, 막히면 그 부분만 fake 로 되돌린다. 한 번에 다 켜지 않는다.

## 0. 전날 밤까지

- [ ] 각자 브랜치를 PR 로 main 에 머지 (`./test.sh` 통과)
- [ ] `locations.yaml` 실제 좌표 반영 (상엽 · 우현)
- [ ] 각자 PC 에서 `fake_all.launch.py` 로 한 사이클 확인

## 1. 모든 PC 같은 상태 맞추기

```bash
cd ~/3rd_project_ws/src/repair_project
git checkout main && git pull
git rev-parse --short HEAD          # 세 PC 같은 값인지 서로 확인
cd ~/3rd_project_ws && rm -rf build install log
source src/repair_project/setup_env.sh a   # PC 에 맞게 a | b | c
```

- [ ] 유선 IP 가 `fastdds_whitelist.xml` 목록(10.10.0.1~5)에 있는지 `ip -4 addr` 로 확인
- [ ] `echo $ROS_DOMAIN_ID $RMW_IMPLEMENTATION` → `136 rmw_fastrtps_cpp`
- [ ] PC B 에서 `ros2 topic list` 에 다른 PC 토픽이 보이는지

## 2. 단계별로 붙이기

| 단계 | 켜는 것 | 확인 방법 |
|---|---|---|
| ① Isaac | PC A: run_sim.py | `ros2 topic list \| grep robot1` → scan · odom · joint_states · wrist_cam |
| ② 주행 단독 | PC A: `pc_a.launch.py fake_manip:=true` | 아래 send_goal 로 robot1 이동 |
| ③ 비전 단독 | PC C: `pc_c.launch.py` | 아래 service call 로 좌표가 base_link 기준인지 |
| ④ 팔 단독 | PC A: `pc_a.launch.py fake_nav:=true` | 아래 send_goal 로 PLACE preset 동작 |
| ⑤ 관제 + 일부 fake | PC B: `pc_b.launch.py` | `ros2 run repair_control cli smoke` |
| ⑥ 전체 | 모두 진짜 | GUI 로 작업 요청 → 한 사이클 |

```bash
# ② 주행 단독
ros2 action send_goal /robot1/move_to repair_interfaces/action/MoveTo "{x: 0.0, y: 3.0, yaw: 1.57}"
# ③ 비전 단독
ros2 service call /vision/detect repair_interfaces/srv/Detect "{robot_id: robot1, item: part_A}"
# ④ 팔 단독 (mode 1 = PLACE)
ros2 action send_goal /robot1/pick_place repair_interfaces/action/PickPlace "{mode: 1, item: part_A, preset: tray}"
# ⑤ 관제 상태 보기
ros2 run repair_control cli status
```

## 3. 문제가 생기면

- 그 단계만 fake 로 되돌린다: `fake_nav:=true` · `fake_manip:=true` · `pc_c.launch.py use_fake:=true`
- 고친 코드는 **브랜치 → PR** 로. 통합 날에도 main 직접 push 금지.
- 막힌 지점 · 원인 · 해결을 이슈로 남긴다 (발표 트러블슈팅 자료가 됨).
