# 장비 1대(리프트 · 지게차 · 차량)의 상태 · control_node 가 채움 · equipment.yaml 키 = equipment_id
uint8 IDLE=0        # 명령 받을 수 있음
uint8 BUSY=1        # 명령 실행 중
uint8 FAILED=2      # 마지막 명령 실패 · 다음 명령은 받음
uint8 OFFLINE=3     # 장비 액션 서버 없음

string equipment_id # "lift_1" "lift_2" "forklift" "vehicle"
string label        # 화면 표시 이름
string kind         # lift | forklift | vehicle
uint8 state
string position     # lift: lowered | raised | moving | unknown · forklift: 마지막 장소 · vehicle: parking_N | lift_N
bool holding        # 지게차가 화물을 들고 있는지
string command      # 실행 중 · 마지막 명령 ("raise", "pick tire_rack")
string phase        # 장비 서버 피드백
string message      # 마지막 결과 · 거절 이유
