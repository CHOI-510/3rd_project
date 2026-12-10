"""로봇 배정 규칙.

★ Open-RMF 를 붙이면 이 파일이 RMF task 요청으로 바뀌는 자리다.
  관제의 나머지 부분은 pick() 의 결과(RobotHandle 목록)만 쓰므로 영향이 없다.

규칙 (1차)
- 품목 1개 = 로봇 1대
- 지정 로봇이 있으면 그 로봇 (대기 상태여야 함, 배터리 기준은 무시)
- 나머지는 자동: 대기 중 + 배터리 assign_min 이상 → 배터리 높은 순
"""


class Allocator:
    def __init__(self, assign_min: float):
        self.assign_min = float(assign_min)

    def pick(self, robots: dict, n: int, requested=None):
        """성공하면 길이 n 의 RobotHandle 리스트, 불가능하면 None."""
        requested = (list(requested or []) + [''] * n)[:n]
        chosen = [None] * n
        used = set()

        for i, rid in enumerate(requested):
            if not rid:
                continue
            r = robots.get(rid)
            if r is None or not r.available() or rid in used:
                return None
            chosen[i] = r
            used.add(rid)

        candidates = sorted(
            (r for r in robots.values()
             if r.id not in used and r.available() and r.battery >= self.assign_min),
            key=lambda r: -r.battery)

        for i in range(n):
            if chosen[i] is None:
                if not candidates:
                    return None
                chosen[i] = candidates.pop(0)
        return chosen
