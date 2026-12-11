# 협업 규칙

## 흐름

```
이슈 만들기 → 브랜치 따기 → 커밋 → ./test.sh → PR → 리뷰 1명 승인 → main 머지 → 브랜치 삭제
```

- **main 에 직접 push 금지.** 모든 변경은 PR 로만 들어간다.
- 작업 하나 = 이슈 하나 = 브랜치 하나. 큰 작업은 이슈를 쪼갠다.

## 브랜치 이름

```
{type}-{이슈번호}-{짧은-설명}
```

| type | 언제 |
|---|---|
| `feat` | 기능 개발 |
| `fix` | 버그 수정 |
| `docs` | 문서 · 주석 |
| `chore` | 설정 · launch · yaml 좌표 · 빌드 · .gitignore 처럼 기능도 버그도 아닌 것 |

예) `feat-12-move-to-server` · `fix-15-detect-tf-frame` · `docs-3-readme` · `chore-20-locations-yaml`

## 커밋 메시지

```
{type}({scope}): {내용}
```

- type 은 브랜치와 같은 4가지. 내용은 한글로, "무엇을 했는지" 한 줄.
- 한 커밋에는 한 가지 변경만.

| scope | 패키지 · 폴더 |
|---|---|
| `interfaces` | repair_interfaces |
| `common` | repair_common (names.py · yaml) |
| `control` | repair_control |
| `database` | repair_database (SQLite · db_report) |
| `gui` | repair_gui (관리자 PyQt) |
| `web` | repair_web (작업자 웹) |
| `nav` | repair_navigation |
| `manip` | repair_manipulator |
| `vision` | repair_vision |
| `bringup` | repair_bringup |
| `equipment` | repair_equipment (차량 · 지게차 · 리프트, 2차 후보) |
| `isaac` | isaacpjt |
| `repo` | README · docs/ · 규칙 · 스크립트 등 레포 전체 |

```
feat(control): 작업 요청 시 로봇 자동 배정
feat(nav): 도착 후 정차 보정 추가
fix(vision): base_link 좌표 변환 오류 수정
chore(common): locations.yaml 실제 좌표 반영
docs(repo): PC별 실행 순서 추가
```

## PR

- 제목은 커밋 메시지 규칙과 같게. 본문은 템플릿을 채운다 (`Closes #이슈번호` 로 이슈 자동 종료).
- **머지 전 `./test.sh` 통과.** yaml 을 고쳤으면 특히 (설정 일관성 테스트가 있음).
- 은정·지환 중 1명 승인 후 머지. 머지는 PR 을 연 사람이 한다.
- **승인은 은정·지환 중 1명. repair_interfaces 변경은 은정 리뷰를 권장하고, 머지 후 단톡에 공지**
  세 PC 가 같은 버전이어야 통신되므로 머지되면 모두 pull → 다시 빌드.

## 새 패키지를 추가할 때

PR 하나에 같이 넣는다: 패키지 README (담당 · PC · 실행 · 완료 기준), 루트 README 의 「구성 및 담당」 표 한 줄,
이 문서의 scope 표 한 줄, `.github/CODEOWNERS` 한 줄, `test.sh` 에 테스트 폴더가 있으면 경로 추가.

## 이슈

`.github/ISSUE_TEMPLATE` 의 feat · fix · docs 템플릿을 쓴다. 담당자(Assignees)를 꼭 지정한다.

## main 보호 설정 (레포 관리자 1회)

GitHub → Settings → Branches → Add branch ruleset (또는 protection rule) → `main`
- Require a pull request before merging · Required approvals 1
- Require review from Code Owners (CODEOWNERS 의 아이디를 채운 뒤)
- Block force pushes
