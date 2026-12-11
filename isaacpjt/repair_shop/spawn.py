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
    if env and os.path.exists(path):
        open_stage(path)                     # 장면 파일 통째로 열기 (맵 · 로봇 · 소품 · 저장된 그래프 포함)
        # The EKF owns odom -> base_link. Disable that one publisher in older
        # copies of the shared scene as well, while keeping odom and laser TF.
        stage = get_current_stage()
        odom_tf = stage.GetPrimAtPath('/World/Robot1ROS2/OdomTF')
        if odom_tf and odom_tf.IsActive():
            with Usd.EditContext(stage, stage.GetSessionLayer()):
                odom_tf.SetActive(False)
        print(f'[spawn] 장면 열기: {path}')
    else:
        print(f'[spawn] !! env_usd 없음: {path} → 빈 장면으로 시작')

    world = World(stage_units_in_meters=1.0)
    if cfg.get('spawn_from_config', False):
        # TODO: robots / items 를 sim_config.yaml 기준으로 배치 (4대 확장 때)
        print('[spawn] spawn_from_config: true 는 아직 TODO')
    return world
