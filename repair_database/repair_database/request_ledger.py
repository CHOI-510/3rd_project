"""RMF 요청 원장: 보내기 전에 기록하고, 정지 확인 전에는 닫지 않는다.

repair_rmf agent/l3-task-management 1c7210e 의 tools/l3/task_management/request_ledger.py (구현 17aca59) 를
관제 DB 안으로 옮긴 것. 상태 전이는 같고, 로봇 · 목적지 · released_at(정지 확인)을 더했다.
  new → submitting → accepted | uncertain | terminal   (claim 이후 같은 요청은 다시 보내지 않는다)
쓰기 실패는 삼키지 않는다: 기록 못 하면 보내지 않는다.
"""
import hashlib
import json
import time
import uuid


class RequestLedger:
    def __init__(self, db):
        self.db = db
        db._exec('PRAGMA synchronous=FULL')      # 전송 전 기록이 전원 차단에도 남아야 한다

    def get(self, key):
        rows = self.db._all('SELECT * FROM rmf_requests WHERE request_id=?', (key,))
        return rows[0] if rows else None

    def count(self, prefix):
        return len(self.db._all('SELECT 1 FROM rmf_requests WHERE substr(request_id,1,?)=?', (len(prefix), prefix)))

    def register(self, key, payload, scope, robot_id, destination):
        """처음이면 new 로 만든다. 같은 키의 내용 · 배포가 다르면 False."""
        canonical = json.dumps(payload, sort_keys=True, separators=(',', ':'), allow_nan=False)
        digest = hashlib.sha256(canonical.encode()).hexdigest()
        now = time.time()
        with self.db.transaction():
            self.db._exec(
                "INSERT INTO rmf_requests (request_id, payload_hash, request_type, scope, wire_request_id, "
                "robot_id, destination, created_at, updated_at, phase) VALUES (?,?,?,?,?,?,?,?,?,'new') "
                "ON CONFLICT(request_id) DO NOTHING",
                (key, digest, payload['type'], scope, f'repair-control-{uuid.uuid4()}', robot_id, destination,
                 now, now))
        row = self.get(key)
        return row['payload_hash'] == digest and row['scope'] == scope

    def claim(self, key) -> bool:
        """단일 전송 권한. True 를 받은 쪽만 한 번 publish 한다."""
        now = time.time()
        with self.db.transaction():
            return self.db._exec(
                "UPDATE rmf_requests SET phase='submitting', submitted_at=?, updated_at=?, "
                "error='submission_in_doubt' WHERE request_id=? AND phase='new'", (now, now, key)).rowcount == 1

    def uncertain(self, key, reason):
        self.db._exec("UPDATE rmf_requests SET phase='uncertain', error=?, updated_at=? "
                      "WHERE request_id=? AND phase IN ('submitting','uncertain')", (reason, time.time(), key))

    def acknowledge(self, key, reply):
        booking = ((reply.get('state') or {}).get('booking') or {}).get('id')
        if reply.get('success') is False:
            phase, booking, final, error = 'terminal', None, 'rejected', 'rmf_rejected'
        elif reply.get('success') is True and booking:
            phase, final, error = 'accepted', None, None
        else:
            self.uncertain(key, 'missing_booking_or_ambiguous_response')
            return
        self.db._exec(
            "UPDATE rmf_requests SET phase=?, booking_id=?, final_status=?, error=?, response_json=?, "
            "updated_at=? WHERE request_id=? AND phase IN ('submitting','uncertain')",
            (phase, booking, final, error, json.dumps(reply), time.time(), key))

    def release(self, key, final_status):
        """작업 종결 + 정지까지 확인(또는 전송 전 · 확정 거절). 이 뒤에만 다음 요청의 근거가 사라진다."""
        now = time.time()
        self.db._exec("UPDATE rmf_requests SET phase='terminal', final_status=COALESCE(final_status,?), "
                      "released_at=?, updated_at=? WHERE request_id=? AND released_at IS NULL",
                      (final_status, now, now, key))

    def unresolved(self, scope) -> list:
        return self.db._all('SELECT * FROM rmf_requests WHERE scope=? AND released_at IS NULL '
                            'ORDER BY created_at', (scope,))
