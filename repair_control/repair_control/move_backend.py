"""이동 방식 갈아끼우기. 관제 시나리오는 node.mover.go(robot, 장소) 만 부른다.

  ros2 run repair_control control_node --ros-args -p move_backend:=reservations   (기본)
  ros2 run repair_control control_node --ros-args -p move_backend:=rmf

- reservations : 관제가 목적지를 예약하고 /robotN/move_to 를 직접 호출 (reservations.py)
- rmf          : Open-RMF 에 go_to_place 태스크를 보내고 끝날 때까지 기다림.
                 RMF 가 교통 정리를 하고, fleet adapter(repair_rmf 레포)가 /robotN/move_to 를 부른다.
둘 다 성공하면 True, 실패 · 취소면 False 를 돌려주는 같은 모양이라 시나리오 코드는 그대로다.
"""
from .reservations import go as reservation_go


class ReservationBackend:
    name = 'reservations'

    def __init__(self, node):
        self.node = node

    def go(self, robot, loc, check=lambda: None) -> bool:
        return reservation_go(self.node, robot, loc, check)


class RmfBackend:
    """TODO(은정 · RMF 붙일 때)
    1. /task_api_requests (rmf_task_msgs/ApiRequest) 에 robot_task_request 발행
         {"type": "robot_task_request", "robot": robot.id, "fleet": "repair",
          "request": {"category": "compose", "description": {"category": "go_to_place", "phases": [
            {"activity": {"category": "go_to_place", "description": loc}}]}}}
    2. 응답(/task_api_responses)에서 task_id 받기 → 작업 상태 구독으로 completed / failed 대기
    3. check() 로 취소되면 cancel_task 요청 보내고 False
    4. 성공하면 robot.location = loc, True
    장소 이름 = nav graph waypoint 이름, robot.id = fleet adapter 의 로봇 이름 (robot1~4)
    """
    name = 'rmf'

    def __init__(self, node):
        self.node = node

    def go(self, robot, loc, check=lambda: None) -> bool:
        self.node.events.error('move_backend:=rmf 는 아직 구현 전 (repair_control/move_backend.py)')
        return False


BACKENDS = {b.name: b for b in (ReservationBackend, RmfBackend)}


def make_backend(name: str, node):
    if name not in BACKENDS:
        raise ValueError(f'move_backend 는 {list(BACKENDS)} 중 하나: {name}')
    return BACKENDS[name](node)
