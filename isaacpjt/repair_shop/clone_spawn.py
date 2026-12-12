"""복제 spawn (A 방식) · 1차: 로봇 4대

장면에 이미 검증된 robot1(로봇 prim + ROS2 그래프)을 robotN 으로 복제해서 새 장면 파일로 저장한다.
  - 로봇:   /World/robot1      → /World/robotN       (spawn 위치로 이동)
  - 그래프: /World/Robot1ROS2  → /World/RobotNROS2   (namespace · 대상 prim · 센서 경로를 robotN 으로)
  - 복제본 그래프의 /clock 발행 노드는 끔 (/clock 은 robot1 그래프 하나만)
  - 복제본의 OdomTF 도 끔 (odom → base_link 는 EKF 담당)

원본 장면은 건드리지 않고, 같은 폴더에 <원본>_spawn.usda 로 저장한다 (상대 경로 참조가 그대로 유지됨).
OmniGraph 는 장면을 열 때 읽히므로, 복제는 장면을 열기 '전에' 파일로 끝낸다.

sim_config.yaml 예
  spawn_from_config: true
  robots:
    - {name: robot1, prim: /World/robot1, graph: /World/Robot1ROS2, spawn: [-15.5, -7.7, 1.570796],
       tcp_prim: /World/robot1/gripper_center}
       # clone_extra: [/World/Robot1Lidar]   ← 라이다 등이 로봇 prim 밖에 있으면 같이 복제할 경로
    - {name: robot2, clone_from: robot1, spawn: [-12.5, -7.7, 1.570796]}
    - {name: robot3, clone_from: robot1, spawn: [-15.5, -10.3, 1.570796]}
    - {name: robot4, clone_from: robot1, spawn: [-12.5, -10.3, 1.570796]}
  복제본의 prim · graph · tcp_prim 은 원본 값에서 이름만 바꿔 자동으로 채운다.
"""
import math
import os

from pxr import Gf, Sdf, Usd, UsdGeom


def _cap(s):
    return s[:1].upper() + s[1:]


def _spawn_matrix(spawn):
    x, y, yaw = (float(v) for v in spawn)
    return Gf.Matrix4d(Gf.Rotation(Gf.Vec3d(0, 0, 1), math.degrees(yaw)), Gf.Vec3d(x, y, 0.0))


def _swap(text, src, dst):
    """robot1 → robot2 · Robot1 → Robot2 (경로 · namespace · 문자열 공통)."""
    return text.replace(src, dst).replace(_cap(src), _cap(dst))


def _fill_clone_cfg(r, base):
    src, dst = base['name'], r['name']
    r.setdefault('prim', _swap(base['prim'], src, dst))
    r.setdefault('tcp_prim', _swap(base['tcp_prim'], src, dst))
    if base.get('graph'):
        r.setdefault('graph', _swap(base['graph'], src, dst))
    for k, v in base.items():                       # 그 밖의 설정은 원본 값 상속
        r.setdefault(k, v)


def _find_spec_layer(layer, path):
    """path 를 정의한 레이어 (루트 → 서브레이어 순)."""
    if layer.GetPrimAtPath(path):
        return layer
    for sub in layer.subLayerPaths:
        sl = Sdf.Layer.FindOrOpenRelativeToLayer(layer, sub)
        if sl:
            found = _find_spec_layer(sl, path)
            if found:
                return found
    return None


def _retarget(layer, root_path, pairs):
    """복제된 스펙 아래 모든 경로 · 문자열에서 robot1 → robotN."""
    def fix_path(p):
        s = str(p)
        for a, b in pairs:
            s = s.replace(a, b)
        return Sdf.Path(s)

    def fix_listop(listop):
        for field in ('explicitItems', 'prependedItems', 'appendedItems', 'addedItems', 'deletedItems', 'orderedItems'):
            items = list(getattr(listop, field))
            if items:
                setattr(listop, field, [fix_path(i) for i in items])

    def visit(path):
        if not path.IsPropertyPath():
            return
        spec = layer.GetPropertyAtPath(path)
        if spec is None:
            return
        if isinstance(spec, Sdf.RelationshipSpec):
            fix_listop(spec.targetPathList)
        elif isinstance(spec, Sdf.AttributeSpec):
            fix_listop(spec.connectionPathList)
            v = spec.default
            if isinstance(v, str):
                nv = v
                for a, b in pairs:
                    nv = nv.replace(a, b)
                if nv != v:
                    spec.default = nv

    layer.Traverse(root_path, visit)


def _remove_clone_publishers(layer, graph_path):
    off = []

    def visit(path):
        if not path.IsPrimPath():
            return
        prim = layer.GetPrimAtPath(path)
        attr = prim.attributes.get('node:type') if prim else None
        t = str(attr.default) if attr is not None and attr.default is not None else ''
        if 'PublishClock' in t or path.name == 'OdomTF':
            off.append(path)

    layer.Traverse(graph_path, visit)
    _remove_nodes(layer, off)
    return [path.name for path in off]


def _remove_nodes(layer, paths):
    edit = Sdf.BatchNamespaceEdit()
    for path in paths:
        if layer.GetPrimAtPath(path):
            edit.Add(path, Sdf.Path.emptyPath)
    if not layer.Apply(edit):
        raise RuntimeError(f'그래프 노드를 제거할 수 없습니다: {paths}')


def build_spawn_scene(env_path, cfg):
    """robots 의 clone_from 항목을 복제한 장면을 저장하고 그 경로를 돌려준다. 복제할 게 없으면 원본 경로."""
    robots = cfg.get('robots', [])
    by_name = {r['name']: r for r in robots}
    clones = [r for r in robots if r.get('clone_from')]
    if not clones:
        return env_path

    src_layer = Sdf.Layer.FindOrOpen(env_path)
    if src_layer is None:
        raise RuntimeError(f'장면을 열 수 없습니다: {env_path}')
    stem, _ = os.path.splitext(env_path)
    out_path = f'{stem}_spawn.usda'                   # 원본과 같은 폴더 → 상대 참조 유지
    out = Sdf.Layer.FindOrOpen(out_path) if os.path.exists(out_path) else Sdf.Layer.CreateNew(out_path)
    out.TransferContent(src_layer)                    # 원본 내용 복사 (서브레이어 · 참조 경로 그대로)

    stage = Usd.Stage.Open(out, load=Usd.Stage.LoadNone)
    stage.SetEditTarget(Usd.EditTarget(out))

    for r in clones:
        base = by_name.get(r['clone_from'])
        if base is None:
            raise ValueError(f"{r['name']}: clone_from '{r['clone_from']}' 가 robots 에 없음")
        if 'spawn' not in base or 'spawn' not in r:
            raise ValueError(f"{r['name']}: 원본({base['name']})과 복제본 모두 spawn [x, y, yaw] 가 필요")
        _fill_clone_cfg(r, base)
        src, dst = base['name'], r['name']
        pairs = [(f'/World/{src}', f'/World/{dst}'), (f'/World/{_cap(src)}', f'/World/{_cap(dst)}'),
                 (src, dst), (_cap(src), _cap(dst))]

        targets = [(base.get('prim'), r.get('prim'), 'prim'), (base.get('graph'), r.get('graph'), 'graph')]
        targets += [(p, _swap(p, src, dst), 'extra') for p in base.get('clone_extra', [])]  # 로봇 밖에 있는 센서 등
        for sp, dp, key in targets:
            if not sp:
                continue
            layer = _find_spec_layer(out, sp)
            if layer is None:
                raise RuntimeError(f'{key} 원본을 장면에서 못 찾음: {sp}')
            if out.GetPrimAtPath(dp):                  # 장면에 이미 있으면 지우고 새로 복제
                edit = Sdf.BatchNamespaceEdit()
                edit.Add(Sdf.Path(dp), Sdf.Path.emptyPath)
                out.Apply(edit)
            if not Sdf.CopySpec(layer, sp, out, dp):
                raise RuntimeError(f'복제 실패: {sp} → {dp}')
            _retarget(out, Sdf.Path(dp), pairs)
            if key == 'graph':
                off = _remove_clone_publishers(out, Sdf.Path(dp))
                print(f'[spawn] {dp}: 끈 노드 {off}', flush=True)

        # 위치: 원본 루트 변환에 (원본 spawn → 복제 spawn) 차이를 곱한다
        bprim, cprim = stage.GetPrimAtPath(base['prim']), stage.GetPrimAtPath(r['prim'])
        local1 = UsdGeom.Xformable(bprim).GetLocalTransformation()
        delta = _spawn_matrix(base['spawn']).GetInverse() * _spawn_matrix(r['spawn'])
        UsdGeom.Xformable(cprim).MakeMatrixXform().Set(local1 * delta)
        print(f"[spawn] {r['name']}: {r['prim']} · graph {r.get('graph')} · spawn {r['spawn']}", flush=True)

    if cfg.get('physics_lidar'):
        _remove_nodes(out, [Sdf.Path(r['graph']).AppendChild(name)
                            for r in robots if r.get('graph') for name in ('Scan', 'LidarRender')])
    out.Save()
    return out_path
