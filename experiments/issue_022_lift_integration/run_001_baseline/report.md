# run_001_baseline

robot1과 리프트 2대를 올리고 ROS String으로 두 리프트에 동시에 raise를 보냈다.
목표가 0.45 m로 바뀌었지만 캐리지 변위는 lift_1에서 약 0 m,
lift_2에서 약 0.0016 m였고 두 명령 모두 timeout을 반환했다.
측정은 대략 1 Hz wall-clock 샘플이며 물리 스텝은 1/240 s였다.
USD와 PhysX가 같은 높이를 반환했고 30초 이상 물리 진행을 확인했다.
[측정 CSV](measurements.csv) · [환경 및 원본 로그 위치](metadata.json)
