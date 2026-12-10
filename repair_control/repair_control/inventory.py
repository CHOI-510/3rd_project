"""재고 관리. 작업 접수 시 출고, 반납형 품목은 반납 완료 시 입고, 집기 전에 끝나면 되돌림.
on_change(item, count) 를 주면 바뀔 때마다 불린다 (DB 저장용).
"""
import threading
from collections import Counter

from repair_interfaces.msg import InventoryItem


class Inventory:
    def __init__(self, cfg: dict, on_change=None):
        self.items = {k: dict(v) for k, v in (cfg.get('inventory') or {}).items()}
        self.on_change = on_change
        self._lock = threading.Lock()

    def _set(self, item, count):
        self.items[item]['count'] = count
        if self.on_change:
            try:
                self.on_change(item, count)
            except Exception:
                pass                                   # 저장 실패가 관제를 멈추면 안 된다

    def lacking(self, items):
        """부족한 품목 이름, 충분하면 None. 재고 관리 대상이 아닌 품목은 무시."""
        for item, n in Counter(items).items():
            if item in self.items and self.items[item]['count'] < n:
                return item
        return None

    def take(self, item, n=1):
        with self._lock:
            if item in self.items:
                self._set(item, self.items[item]['count'] - n)

    def put(self, item, n=1):
        with self._lock:
            if item in self.items:
                self._set(item, self.items[item]['count'] + n)

    def adjust(self, item, delta):
        with self._lock:
            if item not in self.items:
                return None
            new = self.items[item]['count'] + delta
            if new < 0:
                return None
            self._set(item, new)
            return new

    def to_msgs(self):
        return [InventoryItem(item=k, location=v.get('location', ''),
                              count=int(v['count']), min_count=int(v.get('min', 0)))
                for k, v in self.items.items()]
