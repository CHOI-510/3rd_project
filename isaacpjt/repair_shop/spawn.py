"""환경 · 로봇 · 품목 배치

0.5차: 우현 장면(맵 · 로봇 · 그래프가 이미 들어 있는 USD)을 그대로 연다 (spawn_from_config: false).
       상엽은 그 장면에 드라이버 · 트레이 · 책상을 sim_config.yaml 의 prim 경로로 넣어 저장한다.
"""
import os

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))


def load_config():
    with open(os.path.join(HERE, 'sim_config.yaml'), encoding='utf-8') as f:
        return yaml.safe_load(f)


def spawn_world(cfg):
    from pxr import Usd
    from isaacsim.core.api import World
    from isaacsim.core.utils.stage import get_current_stage, open_stage

    env = cfg.get('env_usd', '')
    path = env if os.path.isabs(env) else os.path.join(HERE, env)
    if env:
        if not os.path.isfile(path):
            raise FileNotFoundError(f'공유 장면 USD가 없습니다: {path}')
        if not open_stage(path):
            raise RuntimeError(f'장면 USD를 열 수 없습니다: {path}')
        # The EKF owns odom -> base_link. Disable that one publisher in older
        # copies of the shared scene as well, while keeping odom and laser TF.
        stage = get_current_stage()
        odom_tf = stage.GetPrimAtPath('/World/Robot1ROS2/OdomTF')
        if odom_tf and odom_tf.IsActive():
            with Usd.EditContext(stage, stage.GetSessionLayer()):
                odom_tf.SetActive(False)
        print(f'[spawn] 장면 열기: {path}')
    world = World(
        physics_dt=1.0 / 240.0, rendering_dt=1.0 / 60.0, stage_units_in_meters=1.0,
    )
    if cfg.get('spawn_from_config', False):
        # TODO: robots / items 를 sim_config.yaml 기준으로 배치 (4대 확장 때)
        print('[spawn] spawn_from_config: true 는 아직 TODO')
    return world
