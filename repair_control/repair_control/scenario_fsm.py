"""작업 실행기 (트레이 방식).

- 운반 · 회수 단계마다 로봇 1대 = 스레드 1개. 로봇끼리 서로 기다리지 않는다.
- 이동은 node.mover.go() — 기본(reservations)은 장소가 차 있으면 wait 지점에서 대기, rmf 면 RMF 가 교통 정리.
- 단계 실패 → 그 로봇 FAILED (그 자리 유지), 작업 FAILED. 다른 로봇은 자기 일을 마치고 복귀.
- 취소 → 진행 중 goal 취소, 각 로봇 충전소 복귀, 작업 CANCELED.
- 비상정지로 끊긴 단계는 실패로 치지 않고, 해제되면 같은 단계부터 다시.
- 인식 · 집기는 관제가 재시도 (최대 MAX_PICK_RETRY 회).
- 운반 중 집기 전에 끝나면(실패 · 취소) 그 품목 재고를 되돌린다.
"""
import threading
import time

from repair_interfaces.msg import RobotState, TaskState

MAX_PICK_RETRY = 2
POLL = 0.2
STATE_NAME = {TaskState.SUCCESS: 'SUCCESS', TaskState.FAILED: 'FAILED', TaskState.CANCELED: 'CANCELED'}


class Aborted(Exception):
    pass


class Cancelled(Exception):
    pass


def wait_estop_clear(node):
    while node.estop:
        time.sleep(POLL)


class ScenarioRunner:
    def __init__(self, node, task, robots):
        self.node = node
        self.task = task
        self.robots = robots
        self.log = node.events
        self.db = getattr(node, 'db', None)

    def start(self):
        self.task.state = TaskState.WORKING
        threading.Thread(target=self._run_safe, daemon=True).start()

    def _run_safe(self):
        try:
            self._run()
        except Exception as ex:                       # 예상 못 한 오류도 작업 상태로 남긴다
            self._finish(TaskState.FAILED, f'관제 내부 오류: {ex}')

    # ── 작업 전체
    def _run(self):
        t, tm = self.task, self.node.tasks
        ok = self._phase([(r, item, tm.plan_deliver(t, item, r), True)
                          for r, item in zip(self.robots, t.items)])
        if t.cancel_event.is_set():
            return self._finish(TaskState.CANCELED, '취소됨')
        if not ok:
            return self._finish(TaskState.FAILED, '운반 실패 · 확인 필요')

        t.state, t.step = TaskState.ASSISTING, '작업자 정비 중 (로봇 복귀)'
        self.log.info('운반 완료 · 정비 시작', task_id=t.id)
        if self.db:
            self.db.task_assisting(t)
        while not t.done_event.wait(POLL):
            if t.cancel_event.is_set():
                return self._finish(TaskState.CANCELED, '취소됨')

        returns = tm.return_items(t)
        if returns:
            t.state, t.step = TaskState.ALLOCATING, '회수 로봇 배정 대기'
            robots = self._allocate(len(returns))
            if robots is None:
                return self._finish(TaskState.CANCELED, '취소됨')
            t.state = TaskState.WORKING
            ok = self._phase([(r, item, tm.plan_return(t, item, r), False)
                              for r, item in zip(robots, returns)])
            if t.cancel_event.is_set():
                return self._finish(TaskState.CANCELED, '취소됨 (트레이 확인 필요)')
            if not ok:
                return self._finish(TaskState.FAILED, '회수 실패 · 확인 필요')
        self._finish(TaskState.SUCCESS, '완료')

    def _finish(self, state, step):
        self.task.state, self.task.step = state, step
        level = 'info' if state == TaskState.SUCCESS else 'warn'
        getattr(self.log, level)(f'작업 {STATE_NAME[state]} · {step}', task_id=self.task.id)
        if self.db:
            self.db.task_finished(self.task, STATE_NAME[state], step)

    def _allocate(self, n):
        n_ = self.node
        while not self.task.cancel_event.is_set():
            with n_.lock:
                robots = n_.allocator.pick(n_.robots, n)
                if robots:
                    for r in robots:
                        r.task_id = self.task.id
                        if r.id not in self.task.robot_ids:
                            self.task.robot_ids.append(r.id)
                    return robots
            time.sleep(POLL)
        return None

    def _phase(self, jobs) -> bool:
        results = {}
        threads = [threading.Thread(target=self._run_robot, args=(*job, results), daemon=True) for job in jobs]
        for th in threads:
            th.start()
        for th in threads:
            th.join()
        return all(results.values())

    # ── 로봇 1대
    def _run_robot(self, robot, item, steps, deliver, results):
        picked = False
        try:
            for s in steps:
                self._exec(robot, s)
                if s.kind == 'detect_pick':
                    picked = True
            results[robot.id] = True
        except Cancelled:
            results[robot.id] = False
            self._go_home(robot, '취소')
        except Aborted as e:
            results[robot.id] = False
            self.log.error(str(e), robot_id=robot.id, task_id=self.task.id)
        except Exception as e:                         # 예상 못 한 오류 → 그 로봇 FAILED
            results[robot.id] = False
            robot.state = RobotState.FAILED
            self.log.error(f'내부 오류: {e}', robot_id=robot.id, task_id=self.task.id)
        finally:
            if deliver and not picked:
                self.node.inventory.put(item)          # 출고 되돌리기
            robot.task_id = ''

    def _go_home(self, robot, why):
        self.task.step = f'{robot.label}: {why} → 충전소 복귀'
        wait_estop_clear(self.node)
        if self.node.mover.go(robot, robot.home):
            robot.state = RobotState.CHARGING
        else:
            robot.state = RobotState.FAILED

    def _check(self):
        if self.task.cancel_event.is_set():
            raise Cancelled()

    def _exec(self, robot, step):
        while True:
            self._check()
            wait_estop_clear(self.node)
            self.task.step = f'{robot.label}: {step.describe()}'
            t0 = time.time()
            ok = self._do(robot, step)
            if self.db:
                self.db.step(self.task.id, robot.id, step.describe(), ok, t0, time.time())
            if ok:
                return
            self._check()
            if self.node.estop:
                continue                                 # 비상정지로 끊김 → 해제 후 같은 단계
            robot.state = RobotState.FAILED
            raise Aborted(f'{step.describe()} 실패')

    def _do(self, robot, s) -> bool:
        k = s.kind
        if k == 'move':
            return self.node.mover.go(robot, s.target, self._check)
        if k == 'home':
            ok = self.node.mover.go(robot, s.target, self._check)
            if ok:
                robot.state = RobotState.CHARGING
            return ok
        if k == 'detect_pick':
            return self._detect_pick(robot, s.target)
        if k == 'place':
            return robot.place(s.target, s.arg)
        if k == 'restock':
            self.node.inventory.put(s.target)
            return True
        raise Aborted(f'알 수 없는 단계 {k}')

    def _detect_pick(self, robot, item) -> bool:
        for attempt in range(1 + MAX_PICK_RETRY):
            if self.node.estop or self.task.cancel_event.is_set():
                return False
            if attempt:
                self.log.warn(f'{item} 재시도 {attempt}/{MAX_PICK_RETRY}', robot_id=robot.id, task_id=self.task.id)
            robot.state = RobotState.DETECTING
            pose = self.node.detector.detect(robot.id, item)
            if pose is None:
                continue
            if robot.pick(item, pose):
                return True
        return False


class SummonRunner:
    """특정 로봇을 특정 장소로 보내기 (작업과 무관). 예약 · 대기 규칙은 똑같이 따른다."""

    def __init__(self, node, robot, location):
        self.node = node
        self.robot = robot
        self.location = location

    def start(self):
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        r = self.robot
        while True:
            wait_estop_clear(self.node)
            if self.node.mover.go(r, self.location):
                break
            if self.node.estop:
                continue
            r.state = RobotState.FAILED
            return
        r.state = RobotState.CHARGING if self.location == r.home else RobotState.WAITING
