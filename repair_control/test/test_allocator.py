from fakes import FakeNode
from repair_interfaces.msg import RobotState


def test_auto_picks_highest_battery_and_skips_low():
    n = FakeNode()
    chosen = n.allocator.pick(n.robots, 2)
    assert [r.id for r in chosen] == ['robot1', 'robot2']          # 95%, 85%


def test_low_battery_robot_never_auto_assigned():
    n = FakeNode()
    chosen = n.allocator.pick(n.robots, 3)
    assert 'robot4' not in [r.id for r in chosen]                  # 35% < 40%


def test_requested_robot_plus_auto():
    n = FakeNode()
    chosen = n.allocator.pick(n.robots, 2, ['robot3', ''])
    assert [r.id for r in chosen] == ['robot3', 'robot1']


def test_requested_robot_ignores_battery_rule():
    n = FakeNode()
    chosen = n.allocator.pick(n.robots, 1, ['robot4'])
    assert chosen[0].id == 'robot4'


def test_busy_robot_not_assignable():
    n = FakeNode()
    n.robots['robot1'].task_id = 'T001'
    assert n.allocator.pick(n.robots, 1, ['robot1']) is None
    assert n.allocator.pick(n.robots, 1)[0].id == 'robot2'


def test_not_enough_robots_returns_none():
    n = FakeNode()
    for r in n.robots.values():
        r.state = RobotState.FAILED
    assert n.allocator.pick(n.robots, 1) is None
