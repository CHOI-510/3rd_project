# L3 요청 중복 접수 감사

**BLOCKED · WorkRequest 멱등 접수.** 협동3 기준 `origin/feat-26-rmf-l23`의 fetch 후 SHA는 `4bd9bc195262c7e99df352f561a054017c4489a4`다. `WorkRequest` 호출에는 재시도와 새 의도를 구별할 식별자가 없어 운영 접수 로직은 변경하지 않았다. `repair_interfaces`, 기본 FSM 및 기존 RMF 원장 동작도 보존했다.

## 식별자와 경계

| 경계 | 관측한 계약 |
| --- | --- |
| GUI·Web·CLI → `/work/request` | `items`, `workplace`, `robot_ids`를 전송한다. 요청 스키마에 client request ID가 없다. 응답에만 `accepted`, `task_id`, `message`가 있다. |
| `ControlNode.on_work_request` | 관제 락 안에서 작업장, 배정 및 재고를 검사한다. `TaskManager.create`가 서버 작업 번호를 발급한 뒤 작업·연결행·재고를 같은 SQLite 트랜잭션으로 기록한다. 커밋 후 시나리오를 시작한다. |
| WorkRequest → 이동 | FSM은 직접 주행을 사용한다. RMF 분기에서 한 관제 작업에 여러 이동이 생길 수 있다. `RmfBackend._claim`은 `task:robot:location:sequence`의 내부 키를 사용하며, 새 관제 task ID가 기존 이동 키를 재사용하지 않는다. |
| SQLite `rmf_requests` → RMF | 내부 키가 PK다. payload digest는 같은 키의 내용 충돌 검사에 쓰인다. `BEGIN IMMEDIATE`에서 `new → submitting` 전환에 성공한 쪽만 전송한다. 고유 wire request ID는 RMF 요청에, booking ID는 RMF 작업 상태에 사용된다. |
| Raw RMF 직접 요청 | `/task_api_requests`에 바로 접수하면 WorkRequest와 관제의 전송 전 claim 경로를 우회한다. 기존 [L3 복구 보고](https://github.com/CHOI-510/repair_rmf/blob/agent/l23-integration/docs/l3_recovery/REPORT.md)는 알려진 booking의 재실행을 사후 취소하는 경로와 제한을 기록한다. 이번 실행에서 raw RMF 요청은 발행하지 않았다. |

## 접수 시나리오

| 시나리오 | 실제 결과 | 목표 판정 |
| --- | --- | --- |
| 동일 본문 연속 접수, 첫 요청 진행 중 | 첫 요청만 등록·시작. 재전송은 동일 작업장의 진행 중 작업 때문에 거절됐으며 기존 접수 응답을 반환하지 않았다. | PARTIAL |
| 동일 본문 동시 접수, 동일 관제 인스턴스 | 두 스레드를 barrier에서 출발시켰다. 작업 행 1개와 시작 호출 1개를 관측했다. | PARTIAL · 작업장 락의 결과 |
| 완료·취소·실패 후 동일 본문 재전송 | 각 상태에서 새 `task_id`로 다시 등록하고 시작 호출을 기록했다. | FAIL · 재전송을 차단하겠다는 목표 기준 |
| 다른 작업장에 별개 작업 연속 접수 | 품목이 같은 두 요청 모두 정상 등록됐으며 ID가 달랐다. | PASS |
| 관제 재시작 후 재전송 | 연결을 닫고 DB를 열어 시작 시의 `abort_unfinished()`를 실행했다. 이전 작업은 CANCELED로 남았고 같은 본문은 새 작업으로 접수됐다. | FAIL · 재시작 후 멱등 목표 기준 |
| 트랜잭션 실패와 복구 | 재고 UPDATE를 실패시켜 앞선 작업·품목·로봇 행과 재고 변경이 롤백됐고 시작 호출은 0회였다. 장애 제거 후 접수를 확인했다. | PASS |
| 동일 내부 RMF 이동 키의 경쟁과 종결 후 재사용 | 두 연결을 별도 스레드에서 동시에 실행했다. claim 1회만 성공했다. completed, canceled, failed 각각 DB 재오픈 후 기존 wire ID와 종결 상태를 돌려받았고 다시 claim할 수 없었다. | PASS · 이동 원장 범위 |

감사 테스트 12건 PASS는 위 현재 동작을 관찰했다는 뜻이다. WorkRequest 멱등 기능 자체는 BLOCKED이며, 표의 목표 FAIL은 그 차이를 기록한다. 전체 회귀 `test.sh`는 한 번 실행해 145건 PASS였다. 실제 관제 프로세스 재시작, 여러 관제 프로세스의 WorkRequest 접수, DDS raw replay 및 실환경 이동은 NOT TESTED다.

## 재현과 증거

```bash
experiments/issue_026_rmf_backend/l3_request_idempotency/reproduce.sh repair-rmf:jazzy
```

Run ID `l3-request-admission.kLGUvqRy`, 2026-12-12 17:02:09–17:03:16 UTC. 테스트 코드 SHA `8d46e97a3fb644ec7434e1997666c8cf82b6fb34`, 실행 시작 시 clean. Jazzy 이미지 `sha256:9b04c567fa221b3a5dfd47ab6f1549deda221c00cf5be224f008c1ad28ed1d51`, Linux x86_64, Python 3.12.3, SQLite 3.45.1. Docker `--network none`, 컨테이너 내부 도메인 141/LOCALHOST. 생성된 ROS 서비스 타입과 실제 SQLite를 사용했다. 관제 콜백을 직접 호출했고 시나리오 시작은 Fake 기록으로 대체했다. 노드·로봇·GPU는 기동하지 않았다. 시간은 벽시계이며 물리 측정은 N/A다.

[종료 코드](/tmp/l3-request-admission.kLGUvqRy/results.tsv) · [감사 로그](/tmp/l3-request-admission.kLGUvqRy/admission.log) · [회귀 로그](/tmp/l3-request-admission.kLGUvqRy/regression.log) · [실행 환경](/tmp/l3-request-admission.kLGUvqRy/manifest.txt). 실행 호스트의 로컬 경로이며 raw 로그와 DB는 커밋하지 않았다. 테스트 컨테이너 제거를 확인했다.
