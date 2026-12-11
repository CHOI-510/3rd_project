"""관제가 다른 노드를 부르는 래퍼.

- RobotHandle : 로봇 1대(주행 + 팔 세트). 관제와 배정 로직은 이 단위로만 생각한다.
                나중에 Open-RMF fleet 의 robot 하나와 1:1 대응.
- DetectClient: 비전 서버 1개 (로봇 4대 공용).

모든 호출은 '블로킹'이다. 관제는 MultiThreadedExecutor 로 돌고,
시나리오는 로봇마다 별도 스레드에서 실행되므로 한 로봇이 기다리는 동안
다른 로봇의 결과 수신이 막히지 않는다. (spin_until_future_complete 금지)
"""
import time

from rclpy.action import ActionClient
from repair_interfaces.action import MoveTo, PickPlace
from repair_interfaces.msg import RobotState
from repair_interfaces.srv import Detect

from repair_common import names
from repair_common.config_loader import location_xyyaw


def wait_future(future, timeout: float):
    """executor 가 다른 스레드에서 돌고 있다는 가정 하에 future 완료를 기다린다."""
    end = time.monotonic() + timeout
    while not future.done():
        if time.monotonic() > end:
            return None
        time.sleep(0.02)
    return future.result()


class RobotHandle:
    def __init__(self, node, robot_id: str, cfg: dict, locs: dict, cb):
        self.node = node
        self.id = robot_id
        self.label = cfg.get('label', robot_id)
        self.home = cfg['home']
        self.battery = float(cfg.get('battery', 100.0))
        self.locs = locs

        self.state = RobotState.CHARGING
        self.task_id = ''
        self.location = self.home      # 마지막 도착 장소
        self.target = ''               # 이동 중 목적지
        self.x, self.y, self.yaw = location_xyyaw(locs, self.home)

        self._move_name = names.ns(robot_id, names.MOVE_TO)
        self._pp_name = names.ns(robot_id, names.PICK_PLACE)
        self._move = ActionClient(node, MoveTo, self._move_name, callback_group=cb)
        self._pp = ActionClient(node, PickPlace, self._pp_name, callback_group=cb)
        self._goal = None
        self._pre_estop = None

    # ── 상태
    def available(self) -> bool:
        return self.task_id == '' and self.state in (RobotState.CHARGING, RobotState.WAITING)

    def to_msg(self) -> RobotState:
        m = RobotState()
        m.robot_id = self.id
        m.state = self.state
        m.battery = float(self.battery)
        m.x, m.y, m.yaw = float(self.x), float(self.y), float(self.yaw)
        m.location = self.location
        m.task_id = self.task_id
        return m

    # ── 명령 (블로킹)
    def move_to(self, location: str, timeout: float = 180.0) -> bool:
        x, y, yaw = location_xyyaw(self.locs, location)
        goal = MoveTo.Goal()
        goal.x, goal.y, goal.yaw = x, y, yaw
        self.target = location
        self.state = RobotState.MOVING
        ok = self._run(self._move, self._move_name, goal, timeout)
        self.target = ''
        if ok:
            self.location = location
        return ok

    def pick(self, item: str, pose, timeout: float = 120.0) -> bool:
        goal = PickPlace.Goal()
        goal.mode = PickPlace.Goal.PICK
        goal.item = item
        goal.pose = pose
        self.state = RobotState.PICKING
        return self._run(self._pp, self._pp_name, goal, timeout)

    def place(self, item: str, preset: str, timeout: float = 120.0) -> bool:
        goal = PickPlace.Goal()
        goal.mode = PickPlace.Goal.PLACE
        goal.item = item
        goal.preset = preset
        self.state = RobotState.PLACING
        return self._run(self._pp, self._pp_name, goal, timeout)

    def cancel(self):
        gh = self._goal
        if gh is not None:
            gh.cancel_goal_async()

    def set_estop(self, on: bool):
        if on:
            if self.state != RobotState.ESTOP:
                self._pre_estop = self.state
            self.state = RobotState.ESTOP
            self.cancel()
        elif self.state == RobotState.ESTOP:
            self.state = self._pre_estop if self._pre_estop is not None else RobotState.CHARGING

    def _run(self, client, name, goal, timeout) -> bool:
        log = self.node.events
        if not client.wait_for_server(timeout_sec=3.0):
            log.error(f'{name} 서버 없음', robot_id=self.id)
            return False
        gh = wait_future(client.send_goal_async(goal), 5.0)
        if gh is None or not gh.accepted:
            log.error(f'{name} goal 거절', robot_id=self.id)
            return False
        self._goal = gh
        res = wait_future(gh.get_result_async(), timeout)
        self._goal = None
        if res is None:
            log.error(f'{name} 시간 초과 ({timeout:.0f}s) → 취소', robot_id=self.id)
            gh.cancel_goal_async()
            return False
        return bool(res.result.success)


class DetectClient:
    def __init__(self, node, cb):
        self.node = node
        self.cli = node.create_client(Detect, names.DETECT, callback_group=cb)

    def detect(self, robot_id: str, item: str, timeout: float = 10.0):
        """성공하면 PoseStamped (robotN/base_link 기준), 실패하면 None."""
        if not self.cli.wait_for_service(timeout_sec=3.0):
            self.node.events.error(f'{names.DETECT} 서버 없음', robot_id=robot_id)
            return None
        req = Detect.Request()
        req.robot_id = robot_id
        req.item = item
        res = wait_future(self.cli.call_async(req), timeout)
        if res is None or not res.success:
            return None
        return res.pose
