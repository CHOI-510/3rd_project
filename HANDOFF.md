# L3 Equipment Executor 인계

기준은 `origin/feat-26-rmf-l23`의 `4bd9bc195262c7e99df352f561a054017c4489a4`다. 작업 브랜치는 `agent/l23-d10-fake-executor`다.

- `repair_control/repair_control/fake_equipment_executor.py`는 작업 등록, RMF Compose 요청, booking 소유권 검사, 장비 실행과 종결을 담당한다.
- `repair_control/repair_control/equipment.py`는 기존 명령의 종결을 받을 수 있도록 선택적 콜백을 제공한다.
- `tools/d10/verify.sh`는 독립 Fake fleet에 실제 RMF dispatcher를 연결한다. 장비 구동, 로봇 이동, 팔 제어 클라이언트를 만들지 않는다.
- `repair_control/test/test_fake_equipment_executor.py`는 수락 전 실행, 소유권 불일치, 장비 인터락, 장비 응답 없는 RMF 완료, RMF 종결 누락, 수락 전 취소 경계를 검증한다.

## 재현

```bash
run=$(mktemp -d /tmp/d10-repro.XXXXXXXX)
ROS_DOMAIN_ID=183 PYTHONDONTWRITEBYTECODE=1 \
  PYTEST_ADDOPTS="-o cache_dir=$run/pytest-cache --basetemp=$run/pytest-tmp" bash test.sh
bash tools/d10/verify.sh "$run/live"
```

E2E에는 로컬 `repair-rmf:jazzy` 이미지와 호스트의 순수 Python `websockets` 패키지 디렉터리가 필요하다. 경로는 `D10_WEBSOCKETS_MODULE`로 지정할 수 있다. Docker는 `--network none`으로 실행하고 컨테이너 안에서 DDS 도메인 183 및 localhost 발견만 사용한다. 실행 시 만든 스케줄러와 dispatcher만 종료한다. 테스트 DB와 출력은 새 출력 디렉터리에 남는다.

## 후속 통합

일반 관제 `WorkRequest` 및 외부 `repair_rmf` 본체 adapter의 Custom Action 연결은 남아 있다. 본체 연결은 그 저장소에서 Compose 고려 정책 및 action callback을 활성화하고, 현재 booking과 소유권을 검증한 뒤 관제의 장비 인터락으로 전달해야 한다. 운영 관제의 일반 정비 요청에는 재고 차감, 로봇 배정 및 기존 단계의 전환 규칙을 함께 설계해야 한다.

D12는 별도 계약으로 제안한다. `WorkRequest` 및 `Summon` 요청에 호출자가 재시도 때 보존하는 `request_id`를 추가하고, 관제는 호출자 범위·ID·요청 내용의 해시·첫 응답을 영속화한다. 같은 ID와 내용이면 첫 응답을 반환하고 내용이 다르면 거절한다. 이번 D10의 내부 토큰은 booking 실행 소유권 확인에만 쓰인다.

측정 자료, 실행 ID 및 미검증 항목은 [REPORT.md](REPORT.md)를 참조한다.

## FSM/RMF 공존 후속 검증

후속 브랜치는 `agent/l23-d10-fsm-compat`이며 기준은 `2c6c5fe8e7dc26b528832b9836157f698d6461da`다. [후속 보고서](D10_FSM_COMPAT_REPORT.md)에 재현 명령, 실행 ID, 원본 위치 및 판정이 있다.

다른 로봇 ID로 장비 실행 및 SQLite 기록이 가능한 경계 결함을 재현했다. D10의 실행 중 Offline 전이와 관제 백엔드의 무중단 전환에는 현재 검증할 수 있는 본체 경로가 없다. 런타임 변경 요청이 성공하더라도 기존 RMF 객체는 유지되며, 재시작 시 미완료 작업은 기존 정책으로 취소된다. 이 브랜치는 테스트 및 관측 자료를 제공한다.

최종 라이브 검증은 `run_20261212T163930089570Z_jeong_d10_fsm_compat_104f6490`이다. [실패 재현 JSON](experiments/issue_026_rmf_backend/run_20261212T163930089570Z_jeong_d10_fsm_compat_104f6490/failure_reproduction.json)에서 실제 배정과 전달 로봇, SQLite 결과, 파라미터 및 재시작 관측을 확인할 수 있다.

## D10 Booking 로봇 가드

작업 브랜치는 `agent/l23-d10-robot-identity-guard`다. 가드는 RMF 상태의 fleet·로봇·진행 상태 및 해당 명령의 실행 허용 목록을 장비 명령 직전에 검증한다. [경계 검증 보고서](D10_FSM_COMPAT_REPORT.md)의 다른 로봇 실행 결함은 당시 기준의 재현이다. 현재 E2E는 두 방향 거절 및 정상 재전달을 검사한다. 결과, 실행 ID와 D7/D11 분리 재현은 [로봇 소유권 수정 보고서](D10_ROBOT_IDENTITY_GUARD_REPORT.md)에 있다.
