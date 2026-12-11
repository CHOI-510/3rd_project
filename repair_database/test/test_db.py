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
