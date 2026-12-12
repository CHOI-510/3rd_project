# Issue #22 사용자 재시험 기록 — lift timeout 및 차량 비정상 거동

## 1. 목적 및 기존 문제

병합된 #24/#25 변경을 사용자의 GPU B Isaac Sim 5.1 환경에서 직접 재시험했다. 확인 목적은 ROS 명령이 Isaac까지 도달하는지와 실제 리프트가 움직여 완료 응답을 내는지 구분하는 것이다.

## 2. 환경 및 구성

| 항목 | 값 |
|---|---|
| Host | IsaacSim01 |
| GPU | RTX 5080 Laptop, 16 GB |
| ROS / Isaac | ROS 2 Jazzy / Isaac Sim 5.1 |
| RMW / Domain | Fast DDS / 138 |
| Branch / base commit | `docs/issue22-lift-retest` / `908e88130dc70ef3e2b53c9cdd56e1a8024026df` |
| 로봇 및 장비 | lift_1, lift_2; 활성 로봇 및 차량 구성은 미확인 |
| 실행 결과 | 로그 원문에 근거한 사용자 제공 기록; 직접 화면/텔레메트리 수집은 없음 |

CPU, RAM, GPU 점유율, 시작/종료 시각, sim step, scene/config 스냅샷은 제공되지 않아 N/A다.

## 3. 실행 절차

재현 명령은 [`commands.sh`](commands.sh)에 보존했다. 사용자 환경에서 Isaac 실행 후 `/lift_1/equip_result` 및 `/lift_2/equip_result`를 echo하고 각 lift에 raise/lower를 발행했다. 로그에서 같은 ID의 raise가 timeout 되기 전에 lower를 발행했으므로 lower는 busy로 거절되었다.

## 4. 실제 결과

| 장비 | 관측된 결과 |
|---|---|
| lift_1 | bridge 대기 로그, `phase raise`, `fail timeout`; 진행 중 lower는 `fail busy` |
| lift_2 | bridge 대기 로그, `phase raise`, `fail timeout`; 진행 중 lower는 `fail busy` |
| 차량 | 사용자는 Play 직후 차량이 튀어 천장에 부딪히는 현상을 보고함 |
| lift_2 주변 | 네모난 더미가 움직임을 막을 수 있다는 의심이 있으나 미확인 |

기계 위치, joint 위치/속도 및 응답까지 걸린 실제 시간은 이번 출력에 없다. 측정 원자료는 [`measurements.csv`](measurements.csv), 기계 판독 요약은 [`summary.json`](summary.json)에 있다.

## 5. 판정과 원인 분석

- **메시지 경로: 부분 PASS.** Bridge가 두 토픽을 구독/대기했고, 각 리프트에서 `phase raise`와 terminal failure가 돌아왔다. 따라서 명령/결과 ROS 연결 및 명령 파싱 단계까지는 동작한 것으로 볼 수 있다.
- **물리 승강 및 완료: FAIL.** 두 lift 모두 `fail timeout`; 실제 위치 변화는 측정되지 않았다. `phase raise`는 완료 성공 응답이 아니다.
- **`fail busy`:** 앞선 raise 작업이 끝나기 전에 lower를 보낸 데 따른 응답으로 보인다. 이 결과만으로 lower 기능 고장을 결론낼 수 없다.
- 재시도 명령에도 `manual-l1-up` ID가 다시 사용된 것으로 보인다. 동일 ID 결과가 재시도 명령에 대한 것인지 로그만으로 구분되지 않으므로, 다음 계측에서는 명령마다 고유 ID를 사용해야 한다.
- **차량 튐:** 실제로 보고된 안전/물리 문제지만, 현재 자료로 lift 충돌, 차량 배치/중복, 초기 관통, drive 설정 또는 physics 초기화 중 무엇이 원인인지 특정할 수 없다.
- **lift_2 더미:** 관찰자의 가설이며, prim/rigid body/joint 관계를 확인하기 전에는 원인으로 확정할 수 없다.

이 결과는 이전 Run 002/003의 성공 기록을 대체하지 않는다. 환경/장면/설정이 같은지 확인되지 않았으므로 기존 성공과 이번 실패 사이의 차이도 아직 인과적으로 설명되지 않았다.

## 6. 환경·리프트 담당자에게 요청할 점검

아래 메시지를 전달하면 된다.

> GPU B의 Issue #22 병합 코드에서 ROS 직접 명령을 재시험했습니다. lift_1/2 bridge 대기 로그와 각 `/lift_N/equip_result`의 `phase raise`는 확인됐지만, 두 lift 모두 `fail timeout`이고 실제 승강은 확인되지 않았습니다. raise가 끝나기 전에 보낸 lower는 `fail busy`였습니다. 추가로 Play 직후 차량이 천장 방향으로 튀는 현상을 보았고, lift_2 주변 네모난 placeholder가 간섭하는지는 미확인입니다. 물리 원인을 추측으로 수정하기 전에 동일 scene/config에서 아래를 함께 확인 부탁드립니다.
>
> 1. 재현 중 차량 튐이 있으면 우선 Play를 멈추고, 현재 USD와 설정을 저장해 주세요. 공용 원본 USD는 덮어쓰지 말아 주세요.
> 2. `sim_config.yaml`, `equipment.yaml`, 실제 stage 경로/선택한 robot 옵션, Isaac 로그를 보존하고 활성된 차량/placeholder 목록을 알려 주세요.
> 3. lift_1/2 각각 carriage, joint, fixed body prim 경로와 body0/body1, joint axis/limit, drive target을 확인해 주세요. placeholder가 차량/패드와 겹치는지도 stage에서 확인해 주세요.
> 4. 단일 lift에 명령 하나씩 수행하고, 이전 명령의 `ok` 또는 terminal failure를 받은 뒤 다음 명령을 보내 주세요. 두 lift를 동시에 시험하는 단계는 단독 승강을 확인한 뒤 진행해 주세요.
> 5. raise/lower 전후 joint position/velocity, carriage world Z, target, physics step 및 wall-clock 시간을 기록해 주세요. 가능하면 화면 캡처와 `/tmp/run_sim.log` 사본도 부탁드립니다.
> 6. 무부하와 차량 탑재를 분리해 시험하고, 실제로 움직이지 않는 단계 및 첫 충돌/비정상 변화가 보이는 시점도 기록해 주세요.
>
> 이 기록에서는 ROS 연결은 확인됐지만 물리 승강은 아직 확인되지 않았습니다. 계측값을 공유해 주시면 기존 구현의 좌표/drive/접촉 가설과 비교하겠습니다.

## 7. 산출물 및 미검증 항목

- 실행 보고서: 이 파일
- 메타데이터/요약/계측: `metadata.json`, `summary.json`, `measurements.csv`
- 명령 기록: `commands.sh`
- 원본 ROS/Isaac 전체 로그, 화면 캡처, 그래프: 사용자 제공 원문 외 별도 파일은 없음. 본 Run에서는 `NOT PROVIDED`.
- 미측정: joint/carriage 위치, 속도, settling, sim rate, 자원 사용량, 실제 timeout 소요시간.
- 테스트 종류: 사용자 GPU 환경의 수동 ROS 토픽 재시험 보고. 자동/pytest 실험이 아님.

## 8. 재현 및 다음 단계

명령은 [`commands.sh`](commands.sh)를 참고하되, ROS echo/publish는 별도 터미널에서 실행한다. 먼저 차량 튐과 리프트 prim/접촉을 시각적으로 확인하고, 무부하 단일 lift부터 계측한다. 성공 응답과 실제 위치 이동이 함께 확인되기 전까지 AC1은 미완료다.
