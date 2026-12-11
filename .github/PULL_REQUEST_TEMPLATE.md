## 관련 이슈
Closes #

## 변경 내용
-

## 테스트
- [ ] `./test.sh` 통과
- [ ] `./test.sh --smoke` 통과 (또는 `fake_all.launch.py` 로 한 사이클 확인)
- [ ] 실제 환경(Isaac) 확인 — 했으면 체크, 못 했으면 이유:

## 체크
- [ ] `repair_interfaces` 변경 있음 → 은정 리뷰 + 머지 후 공지 (모든 PC 클린 빌드)
- [ ] `locations.yaml` · `robots.yaml` · `inventory.yaml` 변경 있음
- [ ] 토픽 · 서비스 이름을 `names.py` 에서만 가져옴
- [ ] 관련 README · `docs/` 를 같이 고침 (새 패키지면 CONTRIBUTING 의 「새 패키지를 추가할 때」)
- [ ] 한 PR 에 한 가지 변경 (섞였으면 이유:)

## 스크린샷 · 로그 (선택)
