"""Isaac 쪽 팔 명령 수신 (PC A · isaac_python 전용) · isaacpjt/repair_shop/arm_link.py 로 복사

표준 메시지(std_msgs/String)만 쓴다. repair_interfaces import 금지.
반드시 enable_extension('isaacsim.ros2.bridge') + simulation_app.update() 이후에 import 한다.

약속 (docs/04_팔_연동_약속.md)
  구독 /<ns>/arm_cmd    : "<id> pick <item>"  |  "<id> place <preset>"
  발행 /<ns>/arm_result : "<id> ok"           |  "<id> fail <이유>"

run_sim.py 메인 루프에서 매 프레임:
    link.spin()                      # 새 명령 받기
    cmd = link.take()                # (id, 'pick', 'driver') 또는 None
    ... 팔 동작 상태머신이 끝나면 ...
    link.reply(cid, True)            # 또는 link.reply(cid, False, 'grasp_lost')
"""
import rclpy
from std_msgs.msg import String

ARM_CMD = 'arm_cmd'          # repair_common/names.py 와 같은 값 (Isaac 은 import 못 해서 복사)
ARM_RESULT = 'arm_result'


class ArmLink:
    def __init__(self, ns: str):
        if not rclpy.ok():
            rclpy.init()
        self.ns = ns
        self.node = rclpy.create_node(f'isaac_arm_link_{ns}')
        self.pub = self.node.create_publisher(String, f'/{ns}/{ARM_RESULT}', 10)
        self.node.create_subscription(String, f'/{ns}/{ARM_CMD}', self._on_cmd, 10)
        self._queue = []
        self._seen = set()           # 같은 id 두 번 실행 방지
        print(f'[arm_link] /{ns}/{ARM_CMD} 대기')

    def _on_cmd(self, msg: String):
        parts = msg.data.strip().split()
        if len(parts) != 3 or parts[1] not in ('pick', 'place'):
            print(f'[arm_link] 형식 오류 무시: "{msg.data}"')
            return
        cid, op, arg = parts
        if cid in self._seen:
            return
        self._seen.add(cid)
        self._queue.append((cid, op, arg))
        print(f'[arm_link] ← {cid} {op} {arg}')

    def spin(self):
        rclpy.spin_once(self.node, timeout_sec=0.0)

    def take(self):
        return self._queue.pop(0) if self._queue else None

    def reply(self, cid: str, ok: bool, reason: str = ''):
        text = f'{cid} ok' if ok else f'{cid} fail {reason or "unknown"}'
        self.pub.publish(String(data=text))
        print(f'[arm_link] → {text}')

    def close(self):
        self.node.destroy_node()


# ── 팔 동작 상태머신 뼈대 (상엽 · UR10e + 2F-140 에 맞게 채움) ───────────────
class ArmTask:
    """pick: 물체 위 → 내려가기 → 닫기 → 들기 → 확인 / place: preset 위 → 내려가기 → 열기 → 올라가기.

    매 프레임 step() 을 부르고, done 이 True 가 되면 ok / reason 을 읽는다.
    목표 좌표는 '월드 기준' — Isaac 이 로봇 베이스 위치를 알기 때문에 정차가 조금 틀어져도 맞춰 간다.
    """

    def __init__(self, op, arg, robot, cfg):
        self.op, self.arg, self.robot, self.cfg = op, arg, robot, cfg
        self.done, self.ok, self.reason = False, False, ''
        self.phase = 0

    def step(self):
        # TODO(상엽)
        #  pick : target = 물체 prim 월드 좌표 (예: /World/items/driver) → 위 0.10 m 접근 → 하강 → 그리퍼 닫기 → 0.15 m 들기
        #         들고 나서 물체 z 가 처음보다 0.05 m 이상 올라갔으면 ok, 아니면 fail 'grasp_lost'
        #  place: target = cfg['place_targets'][arg] 월드 좌표 → 위 접근 → 하강 → 그리퍼 열기 → 올라가기 → 홈 자세
        #  팔 제어: UR10 RMPflow(isaacsim motion generation) 또는 IK + ArticulationController
        #  한 단계당 최대 시간 넘으면 fail 'timeout'
        self.done, self.ok = True, False
        self.reason = 'not_implemented'
