"""Isaac 쪽 장비 명령 수신 · 실행 (PC A · isaac_python 전용) · 리프트 1 · 2 · 지게차 · 차량

표준 메시지(std_msgs/String)만 쓴다. repair_interfaces import 금지.
반드시 enable_extension('isaacsim.ros2.bridge') + simulation_app.update() 이후에 import 한다.

약속 (docs/EQUIPMENT.md · ROS 쪽은 repair_equipment/equipment_bridge_server.py)
  구독 /<장비>/equip_cmd    : "<id> <operation> [target]"  |  "<id> stop"
  발행 /<장비>/equip_result : "<id> ok"  |  "<id> fail <이유>"  |  "<id> phase <진행>"

구성
  EquipmentLink   : ROS 토픽 받기 · 결과 보내기 (arm_link.ArmLink 와 같은 구조)
  EquipmentRunner : 명령 1개씩 실행 · stop 처리 · 매 프레임 step()
  LiftMotion      : 리프트 프리즘 조인트 drive 목표 높이 → PhysX 캐리지 높이로 완료 판정 (상엽 carlift_test.py 방식)
  spawn_equipment : Play 전에 리프트를 Station 자리에 불러옴 (lift_setup.py)
  (지게차 · 차량) : TODO(상엽) — 같은 모양의 클래스를 만들어 MOTIONS 에 등록

sim_config.yaml 예
  equipment:
    lift_1: {kind: lift, spawn: {station: /World/Station1, car: true, car_placeholder: /World/Car1}}
    lift_2: {kind: lift, spawn: {station: /World/Station2}}
    # 이미 장면에 있는 리프트면 spawn 대신 joint · carriage 경로를 직접
    # lift_1: {kind: lift, joint: /World/car_lift/car_lift/LiftPrismaticJoint, carriage: /World/car_lift/car_lift/car_lift_carriage}
"""
import time

import rclpy
from std_msgs.msg import String

EQUIP_CMD = 'equip_cmd'          # repair_common/names.py 와 같은 값 (Isaac 은 import 못 해서 복사)
EQUIP_RESULT = 'equip_result'


class EquipmentLink:
    def __init__(self, eid: str):
        if not rclpy.ok():
            rclpy.init()
        self.eid = eid
        self.node = rclpy.create_node(f'isaac_equipment_link_{eid}')
        self.pub = self.node.create_publisher(String, f'/{eid}/{EQUIP_RESULT}', 10)
        self.node.create_subscription(String, f'/{eid}/{EQUIP_CMD}', self._on_cmd, 10)
        self._queue = []
        self._stops = set()
        self._seen = set()
        print(f'[equipment_link] /{eid}/{EQUIP_CMD} 대기')

    def _on_cmd(self, msg: String):
        parts = msg.data.strip().split()
        if len(parts) < 2:
            print(f'[equipment_link] 형식 오류 무시: "{msg.data}"')
            return
        cid, op, target = parts[0], parts[1], (parts[2] if len(parts) > 2 else '')
        if op == 'stop':
            self._stops.add(cid)
            return
        if cid in self._seen:
            return
        self._seen.add(cid)
        self._queue.append((cid, op, target))
        print(f'[equipment_link] ← {cid} {op} {target}')

    def spin(self):
        rclpy.spin_once(self.node, timeout_sec=0.0)

    def take(self):
        return self._queue.pop(0) if self._queue else None

    def stop_requested(self, cid: str) -> bool:
        return cid in self._stops

    def phase(self, cid: str, text: str):
        self.pub.publish(String(data=f'{cid} phase {text}'))

    def reply(self, cid: str, ok: bool, reason: str = ''):
        text = f'{cid} ok' if ok else f'{cid} fail {reason or "unknown"}'
        self.pub.publish(String(data=text))
        print(f'[equipment_link] → {text}')

    def close(self):
        self.node.destroy_node()


class LiftMotion:
    """리프트 1대. start(op, target) 후 매 프레임 step() → 'running' | 'done' | 'fail:<이유>'."""

    TOL = 0.01          # 목표 높이 오차 (m)
    TIMEOUT = 30.0

    def __init__(self, cfg: dict):
        self.joint = cfg['joint']
        self.carriage = cfg['carriage']
        self.heights = dict(cfg.get('heights') or {'lowered': 0.0, 'raised': 0.45})   # 0.45 = 상엽 검증 최대
        self.base_z = None
        self.goal = None
        self.deadline = 0.0

    def _stage(self):
        import omni.usd
        return omni.usd.get_context().get_stage()

    def _z(self):
        from lift_setup import carriage_height
        return carriage_height(self.carriage)

    def _set_target(self, h):
        from pxr import UsdPhysics
        prim = self._stage().GetPrimAtPath(self.joint)
        if not prim:
            return False
        UsdPhysics.DriveAPI(prim, 'linear').GetTargetPositionAttr().Set(float(h))
        return True

    def start(self, op, target):
        if self.base_z is None:
            self.base_z = self._z()                # 처음 본 높이 = 내려간 상태 기준
        if self.base_z is None:
            return 'fail:carriage_prim_not_found'
        key = {'raise': 'raised', 'lower': 'lowered'}.get(op)
        if key is None:
            return f'fail:unknown_op_{op}'
        self.goal = float(self.heights[key])
        if not self._set_target(self.goal):
            return 'fail:joint_prim_not_found'
        self.deadline = time.monotonic() + self.TIMEOUT
        return 'running'

    def step(self):
        z = self._z()
        if z is None:
            return 'fail:carriage_prim_not_found'
        if abs((z - self.base_z) - self.goal) < self.TOL:
            return 'done'
        if time.monotonic() > self.deadline:
            return 'fail:timeout'
        return 'running'

    def stop(self):
        z = self._z()
        if z is not None and self.base_z is not None:
            self._set_target(z - self.base_z)       # 지금 높이에서 멈춤
        self.goal = None


MOTIONS = {'lift': LiftMotion}      # TODO(상엽 · 2차): 'forklift': ForkliftMotion, 'vehicle': VehicleMotion


def spawn_equipment(cfg_equipment: dict):
    """Play 전에 부른다. spawn 이 있는 장비를 장면에 불러오고 joint · carriage 경로를 채운다.
    실패해도 로봇 쪽은 돌아가야 하므로 그 장비만 끄고 계속한다. 반환: 쓸 수 있는 장비 설정 dict."""
    import omni.usd
    from lift_setup import spawn_lift
    stage = omni.usd.get_context().get_stage()
    ok = {}
    for eid, ec in (cfg_equipment or {}).items():
        ec = dict(ec or {})
        if ec.get('enabled', True) is False:
            continue
        try:
            if ec.get('kind') == 'lift' and ec.get('spawn'):
                ec.update(spawn_lift(stage, eid, ec['spawn']))
                print(f'[equipment] {eid} 배치 · {ec["joint"]}')
            ok[eid] = ec
        except Exception as ex:
            print(f'[equipment] {eid} 배치 실패 → 이 장비는 끔: {ex}')
    return ok


class EquipmentRunner:
    """장비 1대 · 명령 하나씩. run_sim 이 매 프레임 step() 을 부른다."""

    def __init__(self, eid: str, cfg: dict):
        self.eid = eid
        self.link = EquipmentLink(eid)
        cls = MOTIONS.get(cfg.get('kind'))
        self.motion = cls(cfg) if cls else None
        self.cur = None

    def step(self):
        self.link.spin()
        if self.cur is None:
            cmd = self.link.take()
            if cmd is None:
                return
            cid, op, target = cmd
            if self.link.stop_requested(cid):        # 큐에 있는 동안 정지됨 → 움직이지 않고 정지 확인
                self.link.reply(cid, False, 'stopped')
                return
            if self.motion is None:
                self.link.reply(cid, False, 'not_implemented')
                return
            r = self.motion.start(op, target)
            if r.startswith('fail'):
                self.link.reply(cid, False, r.split(':', 1)[-1])
                return
            self.cur = cid
            self.link.phase(cid, f'{op} {target}'.strip())
            return
        if self.link.stop_requested(self.cur):
            self.motion.stop()
            self.link.reply(self.cur, False, 'stopped')
            self.cur = None
            return
        r = self.motion.step()
        if r == 'running':
            nxt = self.link.take()
            if nxt:
                self.link.reply(nxt[0], False, 'busy')
            return
        self.link.reply(self.cur, r == 'done', '' if r == 'done' else r.split(':', 1)[-1])
        self.cur = None
