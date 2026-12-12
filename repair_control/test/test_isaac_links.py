"""Isaac 쪽 문자열 링크 (팔 · 장비) — ROS · Isaac 없이 정지 처리만 (PR #17 리뷰 3차)."""
import os
import sys
import types

import pytest

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))


class Pub:
    def __init__(self):
        self.out = []

    def publish(self, m):
        self.out.append(m.data)


@pytest.fixture
def fake_ros(monkeypatch):
    node = types.SimpleNamespace(pub=Pub(), cb=None)
    node.create_publisher = lambda *a: node.pub
    node.create_subscription = lambda t, name, cb, q: setattr(node, 'cb', cb)
    node.destroy_node = lambda: None
    rclpy = types.ModuleType('rclpy')
    rclpy.ok, rclpy.init = (lambda: True), (lambda: None)
    rclpy.create_node = lambda n: node
    rclpy.spin_once = lambda *a, **k: None
    msg = types.ModuleType('std_msgs.msg')

    class String:
        def __init__(self, data=''):
            self.data = data
    msg.String = String
    monkeypatch.setitem(sys.modules, 'rclpy', rclpy)
    monkeypatch.setitem(sys.modules, 'std_msgs', types.ModuleType('std_msgs'))
    monkeypatch.setitem(sys.modules, 'std_msgs.msg', msg)
    monkeypatch.syspath_prepend(os.path.join(REPO, 'isaacpjt', 'repair_shop'))
    for m in ('equipment_link',):
        sys.modules.pop(m, None)
    node.send = lambda text: node.cb(String(text))
    return node


def test_equipment_stop_while_queued_never_starts(fake_ros):
    import equipment_link as E
    started = []

    class Motion:
        def __init__(self, cfg):
            pass

        def start(self, op, target):
            started.append(op)
            return 'running'

        def step(self):
            return 'running'

        def stop(self):
            pass
    E.MOTIONS['lift'] = Motion
    r = E.EquipmentRunner('lift_1', {'kind': 'lift'})
    fake_ros.send('s-1 raise')
    fake_ros.send('s-1 stop')                            # 시작 전에 정지
    r.step()
    assert started == [] and fake_ros.pub.out[-1] == 's-1 fail stopped'


def test_equipment_stop_while_running(fake_ros):
    import equipment_link as E
    stopped = []

    class Motion:
        def __init__(self, cfg):
            pass

        def start(self, op, target):
            return 'running'

        def step(self):
            return 'running'

        def stop(self):
            stopped.append(True)
    E.MOTIONS['lift'] = Motion
    r = E.EquipmentRunner('lift_1', {'kind': 'lift'})
    fake_ros.send('s-2 raise')
    r.step()
    fake_ros.send('s-2 stop')
    r.step()
    assert stopped and fake_ros.pub.out[-1] == 's-2 fail stopped'
