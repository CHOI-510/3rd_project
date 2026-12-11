"""yaml 일관성 검사 — 좌표 · 이름을 고친 뒤 PR 전에 꼭 돌린다.
장소 이름 오타 하나면 통합 날 로봇이 KeyError 로 멈추기 때문.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..')))
os.environ.setdefault('REPAIR_CONFIG_DIR', os.path.abspath(os.path.join(HERE, '..', 'config')))

from repair_common.config_loader import load_inventory, load_locations, load_robots  # noqa: E402

LOCS = load_locations()
ROBOTS = load_robots()
INV = load_inventory()
PLACES = LOCS['locations']
PRESETS = {'tray', 'bin', 'rack', 'observe'}


def test_every_location_has_xyyaw():
    for name, d in PLACES.items():
        assert set(d) >= {'x', 'y', 'yaw'}, name
        assert all(isinstance(d[k], (int, float)) for k in ('x', 'y', 'yaw')), name


def test_wait_points_exist_and_are_not_chained():
    for name, d in PLACES.items():
        if 'wait' in d:
            assert d['wait'] in PLACES, f'{name}: wait {d["wait"]} 없음'
            assert 'wait' not in PLACES[d['wait']], f'{d["wait"]} 에 또 wait 가 있음'


def test_robot_homes_exist_and_unique():
    homes = [r['home'] for r in ROBOTS['robots'].values()]
    assert len(homes) == len(set(homes))
    for h in homes:
        assert h in PLACES, h


def test_workplace_trays_exist():
    for wp, d in LOCS['workplaces'].items():
        assert d.get('tray') in PLACES, f'{wp}: tray {d.get("tray")}'


def test_items_reference_real_places_and_items():
    items = LOCS['items']
    for name, c in items.items():
        assert c['pick_from'] == 'workplace' or c['pick_from'] in PLACES, name
        if 'place_preset' in c:
            assert c['place_preset'] in PRESETS, name
        if 'return_to' in c:
            assert c['return_to'] in PLACES and c['return_preset'] in PRESETS, name
        if 'return_item' in c:
            assert c['return_item'] in items, name


def test_inventory_items_known():
    for name, d in INV['inventory'].items():
        assert name in LOCS['items'], name
        assert d['location'] in PLACES, name
        assert d['count'] >= 0


def test_names_match_config():
    from repair_common import names
    for item in (names.PART_A, names.DRIVER, names.WASTE):
        assert item in LOCS['items']


def test_workplace_parks_exist_and_unique():
    seen = set()
    for wp, d in LOCS['workplaces'].items():
        for p in d.get('park', []):
            assert p in PLACES, f'{wp}: park {p} 없음'
            assert p not in seen, f'{p} 가 두 작업장에 있음'
            seen.add(p)
    assert (LOCS.get('scenario') or {}).get('after_deliver', 'return') in ('stay', 'return')


def test_equipment_config():
    from repair_common.config_loader import load_equipment
    eq = load_equipment()['equipment']
    lifts = {k for k, v in eq.items() if v['kind'] == 'lift'}
    assert lifts, '리프트 없음'
    for k, v in eq.items():
        assert v['kind'] in ('lift', 'forklift', 'vehicle'), k
        assert v.get('ops'), k
        assert 'stop' not in v['ops'], f'{k}: stop 은 관제 공통 명령'
        if v['kind'] == 'vehicle':
            parking = set(load_equipment().get('parking') or [])
            assert set(v['ops']['enter']) <= lifts, f'{k}.enter: 리프트 이름만'
            assert set(v['ops']['exit']) <= parking, f'{k}.exit: 주차 자리 이름만'
            assert v.get('start') in lifts | parking, f'{k}.start'
    starts = [v['start'] for v in eq.values() if v['kind'] == 'vehicle']
    assert len(starts) == len(set(starts)), '차량 시작 위치가 겹침'
    for wp, d in LOCS['workplaces'].items():
        if d.get('lift'):
            assert d['lift'] in lifts, f'{wp}: lift {d["lift"]} 가 equipment.yaml 리프트가 아님'
        if v['kind'] == 'forklift':
            assert v.get('home'), k
