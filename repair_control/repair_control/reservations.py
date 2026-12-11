"""장소 예약 (관제 내부 교통 정리 · RMF 없을 때의 최소 버전).

- 로봇은 목적지를 '예약'해야 출발한다. 한 장소에는 한 로봇만.
- 이미 누가 쓰고 있으면 그 장소의 wait 지점(locations.yaml 의 wait)으로 가서 기다린다.
  wait 지점도 차 있으면 지금 자리에서 기다린다.
- 출발하는 순간 이전 장소 예약은 풀린다.
- 작업장 대기 칸(park)에 서 있는 로봇은 wait 지점으로 옮기지 않고 그 자리에서 기다린다.
경로 자체는 Nav2(A* 계열 플래너)가 짜고, 서로 마주치면 LiDAR 로 피한다.
★ Open-RMF 를 붙이면 이 역할은 RMF traffic schedule 로 넘어간다.
"""
import threading
import time

from repair_interfaces.msg import RobotState

WAIT_POLL = 0.5


class Reservations:
    def __init__(self):
        self._lock = threading.Lock()
        self.owner = {}            # 장소 → robot_id

    def try_acquire(self, loc: str, robot_id: str) -> bool:
        with self._lock:
            cur = self.owner.get(loc)
            if cur in (None, robot_id):
                self.owner[loc] = robot_id
                return True
            return False

    def release_all(self, robot_id: str, keep: str = None):
        with self._lock:
            for loc in [k for k, v in self.owner.items() if v == robot_id and k != keep]:
                del self.owner[loc]

    def snapshot(self) -> dict:
        with self._lock:
            return dict(self.owner)


def go(node, robot, loc: str, check=lambda: None) -> bool:
    """예약 → (필요하면 wait 지점에서 대기) → 이동. check() 는 취소 시 예외를 던지는 용도."""
    res = node.reservations
    wait = node.locs['locations'][loc].get('wait')
    parks = {p for w in node.locs.get('workplaces', {}).values() for p in w.get('park', [])}
    told = False
    while True:
        check()
        if res.try_acquire(loc, robot.id):
            res.release_all(robot.id, keep=loc)
            return robot.move_to(loc)
        if wait and robot.location != wait and robot.location not in parks and res.try_acquire(wait, robot.id):
            res.release_all(robot.id, keep=wait)
            if not robot.move_to(wait):
                return False
        robot.state = RobotState.WAITING
        if not told:
            node.events.info(f'{loc} 사용 중 ({res.snapshot().get(loc)}) → 대기', robot_id=robot.id, task_id=robot.task_id)
            told = True
        time.sleep(WAIT_POLL)
