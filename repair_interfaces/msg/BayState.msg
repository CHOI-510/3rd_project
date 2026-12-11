# 정비구역(작업장) 1곳의 상태 · control_node 가 채움 · workplace = locations.yaml 의 workplaces 키
uint8 EMPTY=0       # 차 없음
uint8 PARKED=1      # 차 들어와 있음 · 작업 없음 (작업 요청 가능 · 출고 가능)
uint8 IN_SERVICE=2  # 정비 작업 진행 중 (출고 불가)
uint8 MOVING=3      # 차가 드나드는 중

string workplace    # "lift_1" "lift_2"
uint8 state
string lift_id      # equipment.yaml 의 리프트
string lift_position # lowered | raised | moving | unknown
string vehicle_id   # 들어와 있는(들어오는) 차 · 없으면 ""
string task_id      # 진행 중 작업 · 없으면 ""
