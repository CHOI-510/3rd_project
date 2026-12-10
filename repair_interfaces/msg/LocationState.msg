uint8 EMPTY=0
uint8 OCCUPIED=1    # 로봇이 있거나 가는 중 (예약)
uint8 BLOCKED=2     # 상태 이상

string name         # locations.yaml 의 이름
uint8 state
string robot_id     # 점유 로봇 (없으면 "")
