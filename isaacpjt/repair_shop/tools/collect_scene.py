#!/usr/bin/env python3
"""USD 장면 + 참조 파일 전부를 한 폴더로 모은다 (Isaac 'Collect As' 의 명령어 버전).

  python3 collect_scene.py <장면.usd> <출력폴더>

- 장면이 참조하는 레이어(서브레이어 · 레퍼런스 · 페이로드)와 에셋(텍스처 등)을 찾아 복사
- 장면 폴더 안의 파일은 같은 상대 구조로, 밖의 파일은 _ext/ 아래로
- 복사한 USD 안의 참조 경로를 새 위치 기준 상대경로로 고쳐서 저장 → 어느 PC 에서 열어도 됨
- http(s):// · omniverse:// 같은 원격 경로는 그대로 둔다 (열 때 인터넷 필요)
필요: pip install usd-core
"""
import os
import shutil
import sys

from pxr import Sdf, UsdUtils

REMOTE = ('http://', 'https://', 'omniverse://', 'omni://', 'file://')
USD_EXT = ('.usd', '.usda', '.usdc', '.usdz')


def main(scene, out_dir):
    scene = os.path.abspath(scene)
    out_dir = os.path.abspath(out_dir)
    root_dir = os.path.dirname(scene)
    layers, assets, unresolved = UsdUtils.ComputeAllDependencies(scene)

    files = {}
    for x in list(layers) + list(assets):
        p = x.realPath if hasattr(x, 'realPath') else str(x)
        if p and not p.startswith(REMOTE) and os.path.isfile(p):
            files[os.path.abspath(p)] = None
    files[scene] = None

    def dest_of(src):
        rel = os.path.relpath(src, root_dir)
        if rel.startswith('..'):
            rel = os.path.join('_ext', src.lstrip('/'))
        return os.path.join(out_dir, rel)

    for src in files:
        files[src] = dest_of(src)
        os.makedirs(os.path.dirname(files[src]), exist_ok=True)
        shutil.copy2(src, files[src])

    fixed = 0
    for src, dst in files.items():
        if not dst.lower().endswith(USD_EXT) or dst.lower().endswith('.usdz'):
            continue
        layer = Sdf.Layer.FindOrOpen(dst)
        if layer is None:
            continue

        def remap(path, src=src, dst=dst):
            nonlocal fixed
            if not path or path.startswith(REMOTE) or '<UDIM>' in path:
                return path
            orig = path if os.path.isabs(path) else os.path.normpath(os.path.join(os.path.dirname(src), path))
            new = files.get(orig)
            if new is None:
                return path
            rel = os.path.relpath(new, os.path.dirname(dst))
            rel = rel if rel.startswith('.') else './' + rel
            if rel != path:
                fixed += 1
            return rel

        UsdUtils.ModifyAssetPaths(layer, remap)
        layer.Save()

    total = sum(os.path.getsize(d) for d in files.values())
    big = [(os.path.getsize(d), d) for d in files.values() if os.path.getsize(d) > 50 * 1024 * 1024]
    print(f'[collect] 파일 {len(files)}개 · 합계 {total / 1024 / 1024:.1f} MB · 경로 수정 {fixed}곳 → {out_dir}')
    print(f'[collect] 장면: {files[scene]}')
    for size, d in sorted(big, reverse=True):
        print(f'[collect] ⚠ 50MB 초과 {size / 1024 / 1024:.1f} MB: {os.path.relpath(d, out_dir)}')
    if unresolved:
        print(f'[collect] ⚠ 못 찾은 참조 {len(unresolved)}개 (원본에서도 깨져 있거나 원격):')
        for u in list(unresolved)[:20]:
            print('   -', u)
    remote = [str(a) for a in list(layers) + list(assets)
              if str(getattr(a, 'realPath', a) or '').startswith(REMOTE)]
    if remote:
        print(f'[collect] 원격 참조 {len(remote)}개는 그대로 둠 (열 때 인터넷 필요)')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    main(sys.argv[1], sys.argv[2])
