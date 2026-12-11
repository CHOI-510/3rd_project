"""Isaac Sim 진입점 (PC A)

실행 (Isaac 터미널):
  isaac_ros
  cd ~/3rd_project_ws/src/repair_project
  isaac_python isaacpjt/repair_shop/run_sim.py

규칙
- isaac_python(3.11) 전용. ROS 쪽 setup_env.sh 를 source 한 터미널에서 실행하지 말 것
- 표준 메시지만 사용 (repair_interfaces import 금지) → 커스텀 인터페이스는 전부 src/ 노드가 처리
- 로봇 namespace · 스폰 위치는 sim_config.yaml (= repair_common/config/robots.yaml 와 같은 이름)

0.5차: 장면(env_usd) 하나 = 우현 맵 장면 + 상엽 팔 동작. 팔은 /<ns>/arm_cmd 를 받으면 ArmTask 로 실행.
"""
import argparse

from isaacsim import SimulationApp

parser = argparse.ArgumentParser(description='Run the Isaac repair shop scene')
parser.add_argument('--headless', action='store_true', help='Run without opening the Isaac GUI')
args, kit_args = parser.parse_known_args()
simulation_app = SimulationApp({
    'headless': args.headless,
    'enable_motion_bvh': True,
    'extra_args': kit_args,
})

# SimulationApp 생성 이후에만 omni / isaacsim 모듈 import 가능
from isaacsim.core.utils.extensions import enable_extension  # noqa: E402

enable_extension('isaacsim.ros2.bridge')
enable_extension('isaacsim.sensors.rtx')
simulation_app.update()                      # bridge 가 켜진 뒤에 rclpy import (arm_link)

from arm_link import ArmLink, ArmTask  # noqa: E402
from arm_motion import ArmMotion  # noqa: E402
from graphs import build_robot_graph  # noqa: E402
from spawn import load_config, spawn_world  # noqa: E402


class RobotArm:
    """로봇 1대의 팔 명령 처리 (명령 받기 → ArmTask 실행 → 결과 보내기)."""

    def __init__(self, world, rcfg, cfg):
        self.link = ArmLink(rcfg['name'])
        self.motion = ArmMotion(world, rcfg, cfg)
        self.rcfg, self.cfg = rcfg, cfg
        self.held = {}                       # pick 에서 잡은 물체를 place 까지 기억
        self.task = None

    def step(self):
        self.link.spin()
        if self.task is None:
            cmd = self.link.take()
            if cmd:
                cid, op, arg = cmd
                self.task = ArmTask(cid, op, arg, self.motion, self.rcfg, self.cfg, self.held)
            return
        self.task.step()
        if self.task.done:
            self.link.reply(self.task.cid, self.task.ok, self.task.reason)
            self.task = None
        else:
            nxt = self.link.take()           # 동작 중 새 명령 → 바로 busy 응답
            if nxt:
                self.link.reply(nxt[0], False, 'busy')


def main():
    cfg = load_config()
    world = spawn_world(cfg)                 # 환경 · 로봇 · 품목 (spawn_from_config: false 면 env_usd 만)
    if cfg.get('build_graphs', False):
        for robot in cfg['robots']:
            build_robot_graph(robot, cfg)    # 로봇별 ROS2 Bridge OmniGraph (namespace 적용)
    world.reset()
    arms = [RobotArm(world, r, cfg) for r in cfg['robots']]
    print(f'[run_sim] 로봇 {[r["name"] for r in cfg["robots"]]} · grasp_mode={cfg.get("grasp_mode", "attach")}')

    while simulation_app.is_running():
        world.step(render=True)
        if world.is_playing():
            for a in arms:
                a.step()

    for a in arms:
        a.link.close()
    simulation_app.close()


if __name__ == '__main__':
    main()
