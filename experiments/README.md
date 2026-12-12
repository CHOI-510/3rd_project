# 실험 및 검증 기록

Python 3로 실행한다. 그래프에는 matplotlib가 필요하며, NVIDIA 사용량은
`nvidia-smi`가 있는 호스트에서 수집한다. 지원하지 않는 시스템 지표와
첫 CPU 샘플은 빈 셀로 남긴다. 두 PC의 시간대와 실행 환경이 달라도 UTC,
호스트, 실험 주제, 난수로 Run ID가 구분된다.

```bash
python3 tools/experiment/record_run.py run \
  --experiment system_integration --issue '#23' \
  --purpose '관제 및 장비 회귀' --condition 'ROS Jazzy, Fake' \
  --output "$PWD/experiments" -- ./test.sh

python3 tools/experiment/record_run.py index --output experiments
python3 tools/experiment/record_run.py plot experiments/<experiment>/<run_id> \
  --x wall_s --y q_m --y target_m
```

고정 경로 로그는 `--log /tmp/run_sim.log`로 지정한다. 비밀값을 제거한
설정과 Git diff를 `--config`로 복사한다. 기기/백엔드/로봇 수/랜덤 시드 등은
`--condition`에 기록한다. 실행 프로세스가 `EXPERIMENT_RUN_DIR`의
`measurements.csv`에 자체 센서·시뮬레이션 지표를 쓰면 도구가 JSON과 PNG/SVG로
정리한다. CSV 헤더 이름에 단위를 붙이고, 시계열을 구분할 때 `series`,
`lift`, 또는 `robot` 열을 쓴다. 물리 데이터가 없으면 시스템 자원만 그린다.

Run 보고서의 명령 종료 결과와 실제 성공 기준을 각각 확인한다. ROS 노드의
정상 종료만으로 물리 구동을 판정할 수 없다. 획득한 스크린샷, 명령 송수신
시간, 샘플링 기준, 실패 원인, 수정 비교, 미검증 항목은 해당 Run 보고서에
추가한다. `metadata.json`은 Run 폴더마다 보존하고 인덱스는 병합 후 다시
생성한다. 일반 Run 커밋에는 인덱스 변경을 스테이징하지 않는다. 기존 Run 파일은 보존한다.

공유할 Run은 가벼운 보고서, 메타데이터, 요약, 그래프 및 재현 코드만 검토 후
스테이징한다. 대용량 로그, 영상, rosbag, DB, 모델 및 덤프는 외부 저장소를
`--output`으로 지정하고 공유 보고서에 위치·용량·열람 방법을 기록한다.
인증값은 명령·로그·설정·diff에서 제거한다. 현재 저장소에는 GitHub Actions 워크플로가 없다. 도입 시 pytest JUnit과 실패 로그를 별도 artifact로 보존할 수 있다.
물리 검증은 GPU에서 수행한 Run으로 기록한다.
