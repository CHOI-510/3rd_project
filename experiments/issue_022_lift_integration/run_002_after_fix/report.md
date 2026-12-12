# run_002_after_fix

Sonata 탑재 lift_1과 무부하 lift_2에서 단독·동시 상승/하강, 정지와 복구를
ROS String으로 시험했다. 상승·하강 결과 9건은 ok였으며 stop은 중간 높이에서
안정화 후 fail stopped였다. Sonata의 실제 상승량은 약 0.4451 m였다.
샘플 간격은 wall-clock 0.15초 이상이며 qd는 샘플 간 시뮬레이션 시간으로 계산했다.

[측정 CSV](measurements.csv) · [실행 검사 코드](verify.py) · [환경 및 원본 로그 위치](metadata.json)
