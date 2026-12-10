uint8 PREPARING=0   # 접수 · 배정 준비
uint8 WORKING=1     # 운반 · 회수 중
uint8 ASSISTING=2   # 작업자 정비 중 (부품은 트레이에, 로봇은 복귀)
uint8 SUCCESS=3
uint8 FAILED=4
uint8 ALLOCATING=5  # 로봇 배정 대기 (회수할 로봇이 빌 때까지)
uint8 CANCELED=6    # 작업자가 취소

string task_id
uint8 state
string workplace    # "lift_1" 등 (locations.yaml workplaces)
ItemRequest[] items
string[] robots     # 이 작업에 참여한 로봇 (운반 + 회수)
string step         # 현재 진행 단계 설명 (GUI 표시용)
