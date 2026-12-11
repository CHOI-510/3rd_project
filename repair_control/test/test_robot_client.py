"""RobotHandle (주행 · 팔 액션 클라이언트) — 가동 확인 · 수락 전 취소 · 늦은 수락 · 쉬는 로봇 취소 (PR #17 리뷰 3차)."""
import threading
import time
import types

import pytest
from fakes import _Log

from repair_common.config_loader import load_locations, load_robots


class Fut:
    def __init__(self, value=None, delay=0.0):
        self.value, self.at, self.cbs = value, time.monotonic() + delay, []

    def done(self):
        return time.monotonic() >= self.at

    def result(self):
        return self.value

    def add_done_callback(self, cb):
        self.cbs.append(cb)


class GH:
    accepted = True

    def __init__(self):
        self.cancelled = False

    def cancel_goal_async(self):
        self.cancelled = True

    def get_result_async(self):
        return Fut(types.SimpleNamespace(result=types.SimpleNamespace(success=not self.cancelled)), 0.05)


class AC:
    """ActionClient 흉내. accept_delay 로 수락을 늦춘다."""
    def __init__(self, node, typ, name, callback_group=None):
        self.name, self.ready, self.accept_delay, self.gh = name, True, 0.0, GH()

    def server_is_ready(self):
        return self.ready

    def wait_for_server(self, timeout_sec=0):
        return self.ready

    def send_goal_async(self, goal):
        self.gh = GH()
        self.fut = Fut(self.gh, self.accept_delay)
        return self.fut


@pytest.fixture
def robot(monkeypatch):
    from repair_control import clients
    monkeypatch.setattr(clients, 'ActionClient', AC)
    monkeypatch.setattr(clients, 'MoveTo', types.SimpleNamespace(Goal=lambda: types.SimpleNamespace()))
    node = types.SimpleNamespace(events=_Log())
    return clients.RobotHandle(node, 'robot1', load_robots()['robots']['robot1'], load_locations(), None)


def test_offline_robot_is_not_available(robot):
    assert robot.available()
    robot._pp.ready = False                              # 팔 서버 없음 (PC A 에서 안 띄움)
    assert not robot.online() and not robot.available()


def test_cancel_before_accept_is_delivered(robot):
    robot._move.accept_delay = 0.3
    out = {}
    th = threading.Thread(target=lambda: out.update(ok=robot.move_to('stock')))
    th.start()
    time.sleep(0.05)
    robot.cancel()                                       # 수락 전 취소
    th.join(3)
    assert robot._move.gh.cancelled and out['ok'] is False


def test_cancel_while_idle_does_not_kill_next_move(robot):
    robot.cancel()                                       # 쉬는 중 취소 · 비상정지
    robot.set_estop(True)
    robot.set_estop(False)
    assert robot.move_to('stock') is True                # 다음 이동은 정상


def test_late_accept_is_cancelled(robot):
    robot._move.accept_delay = 10.0
    ok = robot._run(robot._move, 'move_to', object(), 1.0, accept_timeout=0.1)
    assert ok is False and robot._move.fut.cbs           # 포기하면서 늦은 수락 취소 콜백 등록
    robot._move.fut.cbs[0](robot._move.fut)
    assert robot._move.gh.cancelled
