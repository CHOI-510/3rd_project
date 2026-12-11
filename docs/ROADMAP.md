# 로드맵 · 어디까지 할 수 있나 (12/12 기준)

일정: **12/14(월) 1차 · 12/15(화) 2차 · 12/18(금) 최종 시연**. 남은 개발일은 실질 4~5일.
판단 기준: ● 지금 구조로 바로 됨 · ◐ 하루 ~ 이틀 집중하면 됨 · ○ 최종 전엔 위험 (데모 영상 · 발표 '확장' 으로) · ✕ 이번 과정에선 무리.

## 한눈에

| 영역 | 1차 (12/14) | 2차 (12/15) | 최종 (12/18) 목표 | 확장 (발표에서 '다음 단계') |
|---|---|---|---|---|
| 관제 | 2대 동시 · 대기 모드 ● | 장비 · 정비구역 연동 ● | 입고 → 정비 → 출고 한 흐름 ◐ | Open-RMF fleet adapter ○ |
| 주행 | robot1 · 2 Nav2 ◐ | 4대 · 대기 칸 좌표 ◐ | 충돌 회피 안정화 ◐ | 정밀 주차(마커) ◐ · RMF 교통 ○ |
| 팔 | 실제 파지 (Isaac 스크립트) ◐ | 4대 공통 · 실패 복구 ◐ | **MoveIt (robot1)** ◐ | 강화학습 파지 보정 ○ · 협동(양팔) ○ |
| 비전 (팔) | 손목 카메라 · Detect ◐ | YOLO-seg · 재인식 ◐ | 품목 3종 안정 ◐ | — |
| 비전 (주행) | — | — | 장애물 표시 · 정밀 주차 ○ | 사람 회피 ○ |
| 비전 (관제) | — | CCTV 화면 표시 ◐ | 이상 상황 알림 ○ | — |
| 장비 | 리프트 1 · 2 (Isaac) ◐ | 지게차 ◐ | 차량 입출고 ○ | RMF lift ○ |
| 화면 | GUI · 웹 · DB ● | 정비구역 · 장비 ● | 카메라 영상 ◐ | RMF Web ○ |

**권장 우선순위**: 1차 핵심 경로(2대 · 실제 파지) → 장비(리프트 · 지게차) → MoveIt(robot1) → 비전 3종 확장 → RMF.
RMF 와 협동(양팔)은 **최종 시연의 필수 경로에 넣지 않는다.** 되면 시연에 추가, 안 되면 별도 데모 영상 + 발표의 확장 계획.

---

## 비전 · 셋으로 나눔

`/vision/detect` 는 지금 팔 비전 하나. 세 비전은 **입력 · 출력 · 소비자가 달라서 노드를 나눈다** (관제를 거친다는 규칙은 그대로).

| | 팔 비전 (객체 인식) | 주행 비전 (회피 · 정밀 주차) | 관제 비전 (전체 감시) |
|---|---|---|---|
| 담당 (제안) | 지환 | 우현 | 은정 |
| 입력 | 손목 D455 `/robotN/wrist_cam/*` | 로봇 전방 카메라 · 라이다 · (정밀 주차) 바닥 · 트레이 마커 | 천장 CCTV `/cctv/*/image` (Isaac 카메라) |
| 출력 | `/vision/detect` → `robotN/base_link` 좌표 | Nav2 costmap 장애물 · 정차 보정값 (move_to_server 안에서) | `/control/vision_events` (사람 진입 · 미끄러진 물체 · 로봇 정지 감지) → 관제 알림 |
| 모델 | YOLOv8/11-seg (part_A · driver · waste) · 시뮬 데이터 자동 라벨링 | 1차: 라이다만 · 확장: depth 장애물 · ArUco/AprilTag 정차 | YOLO 사람 · 물체 + 구역 규칙 |
| 지금 상태 | 서버 뼈대 · fake | 라이다 Nav2 · TF 정차 보정 있음 | 없음 |
| 현실 판단 | ◐ 1 ~ 2차 | 정밀 주차 ◐ · 카메라 회피 ○ | 화면 표시 ◐ · 이벤트 ○ |

- 시뮬에서는 Isaac 이 물체 정답 위치 · 세그멘테이션 마스크를 줄 수 있어 **학습 데이터를 자동으로 만든다** (Replicator). 손으로 라벨링하지 말 것.
- 주행 비전의 정밀 주차는 트레이 앞 마커 + 마지막 30 cm 보정이면 충분. 지금의 `move_to_server` 정차 보정 자리에 끼운다.
- 관제 비전은 1단계로 **CCTV 영상을 GUI · 웹에 띄우는 것만**도 시연 효과가 크다 (`web_video_server`).

## 팔 · MoveIt · 강화학습 · 협동

### MoveIt — 최종 목표 (◐)

[mobile_manipulator_set](https://github.com/CHOI-510/mobile_manipulator_set) 에 **같은 로봇(Ridgeback + UR10e + 2F-140 + D455)** 의 URDF · MoveIt 설정(`arm` 그룹 · KDL · OMPL RRTConnect)이 Gazebo 로 검증돼 있다. 관절 이름(`ur_*` · 그리퍼)도 Isaac 장면과 같다 → **재사용 가능**.

Isaac 에 붙이는 방법:

```
MoveIt move_group (mobile_manipulator_set 의 URDF · SRDF)
   └ ros2_control + topic_based_ros2_control  ──/robot1/joint_command──▶ Isaac (ArticulationController)
                                              ◀──/robot1/joint_states──
repair pick_place_server: PickPlace 액션 → MoveIt (접근 · 파지 · 상승 · 놓기)  ← 지금 arm_cmd 자리만 교체
```

- 관제 · 액션 인터페이스는 안 바뀐다 (`pick_place_server.py` 의 `_send()` 자리만 교체 · 처음부터 그렇게 설계함).
- Isaac 쪽: 장면 ROS2 그래프에 `joint_states` 발행 · `joint_command` 구독 노드 추가 (robot1 만 먼저).
- 순서: ① robot1 MoveIt 로 빈 공간 자세 이동 ② 파지 1회 ③ 4대 namespace (move_group 4개는 무거움 → 2대만).
- 판단: robot1 한 대 MoveIt 파지는 **2 ~ 3일 집중하면 가능**. 4대 전부는 최종 전엔 위험.

### 강화학습 (○ · 확장)

`mobile_manipulator_set` 의 MuJoCo 재생에 **파지 보정 훅(닫기 시점 ±150 ms · 부품 위치 오차)** 이 이미 있다 → Gymnasium 환경으로 감싸 오프라인 학습 → 결과 정책을 Isaac 파지 타이밍에 적용.
시연 경로에 넣지 말고 **"시뮬 간 전이(MuJoCo → Isaac) 실험" 으로 별도 결과 슬라이드**가 현실적.

### 협동 — 두 가지 모드 (○ · 확장)

| 모드 | 내용 | 필요한 것 | 판단 |
|---|---|---|---|
| A. 페어 (역할 분담) | 한 대가 잡고 있고 다른 한 대가 작업 · 또는 A 가 집어 B 에게 건넴 (핸드오버) | 관제에 '페어 작업' 시나리오 · 두 팔의 상대 위치 (TF) · 동기화 지점 | **◐ 관제 쪽은 지금 구조로 가능** (대기 모드 · 동기화 ① ② 와 같은 방식). 핸드오버 파지는 MoveIt 이후 |
| B. 양팔처럼 (한 물체를 같이 듦) | 두 로봇이 나란히 붙어 긴 부품을 같이 들어 옮김 | 두 팔을 하나의 MoveIt 그룹으로 (dual-arm SRDF) · 베이스 상대 위치 고정 · 동시 궤적 · 함께 주행 | **○ 최종 전엔 무리** · Isaac 에서 두 로봇을 붙여 고정한 '정적 양팔' 데모 영상은 가능 |

추천: 최종엔 **A(페어) 를 관제 시나리오로** 보여주고, B 는 "MoveIt dual-arm 설계 + 정적 데모" 를 확장 계획으로.

## 관제 · Open-RMF (○ · 확장)

[OpenRMF_Jazzy_Demo](https://github.com/CHOI-510/OpenRMF_Jazzy_Demo) 는 공식 Office 데모(TinyRobot 2대 · Patrol · Delivery · RMF Web)를 Jazzy 에서 재현한 상태. 우리 시스템에 붙이려면:

| 단계 | 할 일 | 비고 |
|---|---|---|
| 1 | 정비소 지도 → Traffic Editor 로 nav graph (waypoint 이름 = `locations.yaml` 장소 이름) | 이름은 처음부터 맞춰 둠 |
| 2 | Fleet adapter (Easy Full Control) — Navigate → `/robotN/move_to`, 상태 ← `amcl_pose` · 관제 배터리 | 주행 코드 변경 없음 |
| 3 | 관제 `move_backend:=rmf` (`RmfBackend` TODO 자리) · 배정은 우리 관제가 그대로 | `allocator.py` · `move_backend.py` |
| 4 | (선택) 리프트를 RMF lift 로 · RMF Web | — |

**충돌 주의**: RMF 데모는 **CycloneDDS · 도메인 142**, 우리는 **FastDDS · 136**. 같은 그래프에서 쓰려면 한쪽으로 맞춰야 한다 (RMF 를 FastDDS · 136 으로 돌리는 쪽이 영향이 작음). 또 142 는 지환님 개인 도메인과 겹친다.
판단: 단계 1 ~ 2 를 별도 브랜치에서 robot1 · 2 로 **"RMF 교통 협상 데모"** 까지는 ◐, 메인 시연에 넣는 건 ○.

## 장비

| | 지금 | 남은 것 |
|---|---|---|
| 리프트 1 · 2 | 관제 · GUI · 웹 · DB · Isaac(상엽 코드 통합) 완료 | Isaac 에서 실제 확인 |
| 지게차 | 관제 · 화면 · fake 완료 | Isaac `ForkliftMotion` (주행 경로 · 포크 조인트) |
| 차량 2대 · 주차 | 관제 · 화면 · 규칙 · fake 완료 | Isaac `VehicleMotion` · 건물 밖 주차 좌표 |

## 외부 레포 연결 방식

`repair.repos` 에 두 레포를 (주석으로) 적어 두었다. 쓰기로 하면 주석을 풀고 `source setup_env.sh` → `<ws>/src/` 에 같이 받아진다.
- `mobile_manipulator_set` 은 ROS 패키지라 같이 빌드된다 (Gazebo · MoveIt 의존성은 실행할 때만 필요).
- `OpenRMF_Jazzy_Demo` 는 자체 스크립트 프로젝트라 **워크스페이스 밖에서 따로** 돌리고, 우리 쪽엔 fleet adapter 패키지(`repair_rmf`)만 새로 만든다.
