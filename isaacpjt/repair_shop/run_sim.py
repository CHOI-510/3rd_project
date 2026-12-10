"""Isaac Sim 진입점 (PC A · 상엽)

실행:  ~/isaacsim/python.sh isaacpjt/repair_shop/run_sim.py
규칙
- isaac_python(3.11) 전용. ROS 쪽 setup_env.sh 를 source 한 터미널에서 실행하지 말 것
- 표준 메시지만 사용 (repair_interfaces import 금지) → 커스텀 인터페이스는 전부 src/ 노드가 처리
- 로봇 namespace · 스폰 위치는 sim_config.yaml (= repair_common/config/robots.yaml 와 같은 이름)
"""
from isaacsim import SimulationApp

simulation_app = SimulationApp({'headless': False})

# SimulationApp 생성 이후에만 omni / isaacsim 모듈 import 가능
from isaacsim.core.utils.extensions import enable_extension  # noqa: E402

enable_extension('isaacsim.ros2.bridge')

from graphs import build_robot_graph  # noqa: E402
from spawn import load_config, spawn_world  # noqa: E402


def main():
    cfg = load_config()
    world = spawn_world(cfg)                 # 환경 · 로봇 · 품목 · 사람
    for robot in cfg['robots']:
        build_robot_graph(robot, cfg)        # 로봇별 ROS2 Bridge OmniGraph (namespace 적용)
    world.reset()
    while simulation_app.is_running():
        world.step(render=True)
    simulation_app.close()


if __name__ == '__main__':
    main()
