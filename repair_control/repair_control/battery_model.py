"""가짜 배터리. Isaac 에 배터리가 없어서 관제가 흉내 낸다.

이동 중: drain_moving 만큼 감소 · 그 외 작업 중: drain_working · 충전소 대기: charge_rate 만큼 증가
"""
from repair_interfaces.msg import RobotState


class BatteryModel:
    def __init__(self, cfg: dict):
        self.drain_moving = float(cfg.get('drain_moving', 0.3))
        self.drain_working = float(cfg.get('drain_working', 0.05))
        self.charge_rate = float(cfg.get('charge_rate', 0.5))

    def update(self, robots, dt: float):
        for r in robots:
            if r.state == RobotState.MOVING:
                d = -self.drain_moving
            elif r.state == RobotState.CHARGING and r.location == r.home:
                d = self.charge_rate
            elif r.state == RobotState.ESTOP:
                d = 0.0
            else:
                d = -self.drain_working
            r.battery = min(100.0, max(0.0, r.battery + d * dt))
