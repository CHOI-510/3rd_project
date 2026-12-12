"""SQLite 기록 · 재고 영속화 (관제 PC 의 파일 하나).

고정값(장소 · 로봇 · 품목)은 yaml 에 두고, 여기는 '바뀌는 값'만:
  inventory   재고 — 관제를 다시 켜도 유지. 비어 있으면 inventory.yaml 로 시작
  tasks       작업 이력 — 요청 · 정비 시작 · 종료 시각, 결과
  task_steps  단계별 소요시간 · 성공 여부 (어디서 실패했는지)
  events      알림 로그 (재시도 · 대기 · 비상정지 · 실패 …)
  equipment_log 장비 명령 이력 (리프트 · 지게차 · 차량 · 결과 · 소요시간)

관제는 멀티스레드라 연결 하나를 락으로 감싸서 쓴다 (check_same_thread=False, WAL).
발표용 숫자: ros2 run repair_database db_report
"""
import os
import sqlite3
import threading
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS inventory (
    item TEXT PRIMARY KEY, location TEXT, count INTEGER NOT NULL, min_count INTEGER NOT NULL DEFAULT 0,
    updated_at REAL);
CREATE TABLE IF NOT EXISTS tasks (
    task_id TEXT PRIMARY KEY, seq INTEGER, workplace TEXT, items TEXT, robots TEXT, state TEXT,
    requested_at REAL, assisting_at REAL, finished_at REAL, note TEXT);
CREATE TABLE IF NOT EXISTS task_steps (
    id INTEGER PRIMARY KEY AUTOINCREMENT, task_id TEXT, robot_id TEXT, step TEXT, ok INTEGER,
    started_at REAL, ended_at REAL);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, level TEXT, robot_id TEXT, task_id TEXT, message TEXT);
CREATE TABLE IF NOT EXISTS equipment_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT, equipment_id TEXT, operation TEXT, target TEXT,
    result TEXT, message TEXT, started_at REAL, ended_at REAL);
"""


def default_path() -> str:
    return os.path.expanduser('~/.ros/repair.db')


class RepairDB:
    def __init__(self, path: str = None):
        path = path or default_path()
        if path != ':memory:':
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self.path = path
        self._lock = threading.Lock()
        self._con = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self._con.row_factory = sqlite3.Row
        with self._lock:
            if path != ':memory:':
                self._con.execute('PRAGMA journal_mode=WAL')
            self._con.executescript(SCHEMA)

    def _exec(self, sql, args=()):
        with self._lock:
            return self._con.execute(sql, args)

    def _all(self, sql, args=()):
        with self._lock:
            return [dict(r) for r in self._con.execute(sql, args).fetchall()]

    def close(self):
        with self._lock:
            self._con.close()

    # ── 재고
    def load_inventory(self, yaml_cfg: dict) -> dict:
        """DB 에 재고가 있으면 그걸, 없으면 inventory.yaml 로 채우고 돌려준다. yaml 에 새로 생긴 품목은 추가."""
        rows = {r['item']: r for r in self._all('SELECT * FROM inventory')}
        now = time.time()
        for item, d in (yaml_cfg.get('inventory') or {}).items():
            if item not in rows:
                self._exec('INSERT INTO inventory VALUES (?,?,?,?,?)',
                           (item, d.get('location', ''), int(d['count']), int(d.get('min', 0)), now))
            else:
                self._exec('UPDATE inventory SET location=?, min_count=? WHERE item=?',
                           (d.get('location', ''), int(d.get('min', 0)), item))
        return {'inventory': {r['item']: {'location': r['location'], 'count': r['count'], 'min': r['min_count']}
                              for r in self._all('SELECT * FROM inventory ORDER BY item')}}

    def save_inventory(self, item: str, count: int):
        self._exec('UPDATE inventory SET count=?, updated_at=? WHERE item=?', (int(count), time.time(), item))

    # ── 작업
    def next_task_seq(self) -> int:
        row = self._all('SELECT MAX(seq) AS m FROM tasks')[0]
        return (row['m'] or 0) + 1

    def task_created(self, task, seq: int):
        self._exec('INSERT OR REPLACE INTO tasks VALUES (?,?,?,?,?,?,?,?,?,?)',
                   (task.id, seq, task.workplace, ','.join(task.items), ','.join(task.robot_ids),
                    'WORKING', time.time(), None, None, ''))

    def task_assisting(self, task):
        self._exec('UPDATE tasks SET state=?, assisting_at=? WHERE task_id=?', ('ASSISTING', time.time(), task.id))

    def task_finished(self, task, state_name: str, note: str = ''):
        self._exec('UPDATE tasks SET state=?, finished_at=?, robots=?, note=? WHERE task_id=?',
                   (state_name, time.time(), ','.join(task.robot_ids), note, task.id))

    def abort_unfinished(self, note: str = '관제 재시작으로 중단') -> list:
        """끝나지 않은 채 남은 작업(관제가 꺼졌을 때 진행 중이던 것)을 CANCELED 로 닫는다 → 닫은 task_id 목록.
        관제 시작 때 한 번 부른다 (메모리의 작업은 재시작하면 사라지므로 DB 에만 고아로 남는다)."""
        rows = self._all('SELECT task_id FROM tasks WHERE finished_at IS NULL ORDER BY seq')
        if rows:
            self._exec('UPDATE tasks SET state=?, finished_at=?, note=? WHERE finished_at IS NULL',
                       ('CANCELED', time.time(), note))
        return [r['task_id'] for r in rows]

    def step(self, task_id, robot_id, step, ok, started_at, ended_at):
        self._exec('INSERT INTO task_steps (task_id, robot_id, step, ok, started_at, ended_at) VALUES (?,?,?,?,?,?)',
                   (task_id, robot_id, step, int(bool(ok)), started_at, ended_at))

    # ── 알림
    def event(self, level, message, robot_id='', task_id=''):
        self._exec('INSERT INTO events (ts, level, robot_id, task_id, message) VALUES (?,?,?,?,?)',
                   (time.time(), level, robot_id, task_id, message))

    def recent_events(self, n=30):
        return list(reversed(self._all('SELECT * FROM events ORDER BY id DESC LIMIT ?', (n,))))

    # ── 통계 (발표 · 상태판)
    def stats(self) -> dict:
        r = self._all("""SELECT COUNT(*) AS total,
                                SUM(state='SUCCESS') AS success,
                                SUM(state='FAILED') AS failed,
                                SUM(state='CANCELED') AS canceled,
                                AVG(CASE WHEN state='SUCCESS' THEN finished_at - requested_at END) AS avg_total,
                                AVG(CASE WHEN assisting_at IS NOT NULL THEN assisting_at - requested_at END) AS avg_deliver
                         FROM tasks WHERE finished_at IS NOT NULL""")[0]
        done = (r['success'] or 0) + (r['failed'] or 0)
        return {
            'total': r['total'] or 0, 'success': r['success'] or 0, 'failed': r['failed'] or 0,
            'canceled': r['canceled'] or 0,
            'success_rate': (r['success'] or 0) / done if done else 0.0,
            'avg_total_sec': r['avg_total'] or 0.0, 'avg_deliver_sec': r['avg_deliver'] or 0.0,
        }

    # ── 장비
    def equipment_done(self, equipment_id, operation, target, result, message, started_at, ended_at):
        """result: SUCCESS | FAILED | STOPPED"""
        self._exec('INSERT INTO equipment_log (equipment_id, operation, target, result, message, started_at, ended_at) '
                   'VALUES (?,?,?,?,?,?,?)', (equipment_id, operation, target, result, message, started_at, ended_at))

    def equipment_stats(self):
        """장비 · 명령별 횟수 · 성공 · 평균 소요 (성공만)."""
        return self._all("""SELECT equipment_id, operation, COUNT(*) AS n, SUM(result='SUCCESS') AS success,
                                   AVG(CASE WHEN result='SUCCESS' THEN ended_at - started_at END) AS avg_sec
                            FROM equipment_log GROUP BY equipment_id, operation ORDER BY equipment_id, operation""")

    def failed_steps(self):
        return self._all("""SELECT step, COUNT(*) AS n FROM task_steps WHERE ok=0
                            GROUP BY step ORDER BY n DESC""")

    def tasks(self, n=50):
        return self._all('SELECT * FROM tasks ORDER BY seq DESC LIMIT ?', (n,))
