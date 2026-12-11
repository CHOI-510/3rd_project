"""팔 · 그리퍼 실제 움직임 (상엽 · isaac_python 전용)

★ 여기만 채우면 된다. 지금 쓰는 pick 테스트 스크립트의 팔 이동 · 그리퍼 코드를 아래 메서드로 옮긴다.
  arm_link.py 의 ArmTask 가 매 프레임 이 메서드들을 불러서 단계를 진행한다.

규칙
- 좌표는 전부 '월드 기준' (m, 쿼터니언 w x y z). 로봇 베이스 위치는 Isaac 이 알고 있으므로 컨트롤러가 반영한다
- 메서드는 '한 프레임 분량'만 하고 바로 돌아온다 (안에서 while 로 기다리지 말 것)
- 반환값: 'running' (아직) · 'done' (도착/완료) · 'fail' (갈 수 없음)
"""


class ArmMotion:
    def __init__(self, world, robot_cfg, cfg):
        self.world = world
        self.robot_cfg = robot_cfg          # sim_config.yaml robots[i] (prim, tcp_prim ...)
        self.cfg = cfg
        # TODO(상엽): 로봇 articulation · 컨트롤러 준비
        #   예) UR10 RMPflow (isaacsim motion generation) 또는 IK + ArticulationController
        #   예) self.robot = world.scene.get_object(...) / SingleArticulation(robot_cfg['prim'])

    def goto(self, pos, quat) -> str:
        """TCP 를 월드 좌표 pos, 자세 quat 로. 매 프레임 호출 · 도착하면 'done'."""
        # TODO(상엽): 컨트롤러에 목표 주고 한 스텝 적용 → TCP 와 목표 거리 < 0.01 m 면 'done'
        return 'done'

    def gripper(self, close: bool) -> str:
        """그리퍼 닫기/열기. 매 프레임 호출 · 다 움직였으면 'done'."""
        # TODO(상엽): 2F-140 finger joint 목표값 적용
        #   attach 모드에서는 끝까지 닫지 말고 공구 두께 정도에서 멈추면 덜 어색함
        return 'done'

    def home(self) -> str:
        """주행용 접은 자세. 매 프레임 호출 · 도착하면 'done'."""
        # TODO(상엽): 홈 관절각으로
        return 'done'
