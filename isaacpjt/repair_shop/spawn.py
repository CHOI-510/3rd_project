"""환경 · 로봇 · 품목 · 사람 배치 (상엽)"""
import os

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))


def load_config():
    with open(os.path.join(HERE, 'sim_config.yaml'), encoding='utf-8') as f:
        return yaml.safe_load(f)


def spawn_world(cfg):
    from isaacsim.core.api import World
    world = World(stage_units_in_meters=1.0)
    # TODO(상엽)
    # 1. cfg['env_usd'] 정비소 로드
    # 2. cfg['robots'] 마다 로봇 USD 를 /World/<name> 에 spawn 위치로 배치
    # 3. cfg['items'] 품목 배치 (부품 · 공구 · 폐부품)
    # 4. 사람 2명 배치
    return world
