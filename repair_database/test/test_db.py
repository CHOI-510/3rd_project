"""SQLite 재고 영속화와 저널 모드."""
import sqlite3
from contextlib import closing

from repair_database.db import RepairDB


def test_inventory_survives_restart(tmp_path):
    path = tmp_path / 'repair.db'
    config = {'inventory': {'part_A': {'count': 5, 'location': 'stock', 'min': 1}}}

    with closing(RepairDB(str(path))) as db:
        assert db.load_inventory(config)['inventory']['part_A']['count'] == 5
        db.save_inventory('part_A', 3)

    with closing(RepairDB(str(path))) as db:
        assert db.load_inventory(config)['inventory']['part_A']['count'] == 3
    with closing(sqlite3.connect(path)) as connection:
        assert connection.execute('PRAGMA journal_mode').fetchone() == ('wal',)


def test_equipment_log_stats(tmp_path):
    with closing(RepairDB(str(tmp_path / 'repair.db'))) as db:
        db.equipment_done('lift_1', 'raise', '', 'SUCCESS', '', 10.0, 14.0)
        db.equipment_done('lift_1', 'raise', '', 'SUCCESS', '', 20.0, 26.0)
        db.equipment_done('lift_1', 'raise', '', 'FAILED', 'timeout', 30.0, 90.0)
        db.equipment_done('forklift', 'pick', 'tire_rack', 'SUCCESS', '', 0.0, 8.0)
        st = {(s['equipment_id'], s['operation']): s for s in db.equipment_stats()}
        assert st[('lift_1', 'raise')]['n'] == 3 and st[('lift_1', 'raise')]['success'] == 2
        assert st[('lift_1', 'raise')]['avg_sec'] == 5.0                     # 실패는 평균에서 제외
        assert st[('forklift', 'pick')]['avg_sec'] == 8.0
