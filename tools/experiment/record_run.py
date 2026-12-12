#!/usr/bin/env python3
"""Record a command and its evidence in a new experiment directory."""
import argparse
import csv
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from uuid import uuid4


def now():
    return datetime.now(timezone.utc).isoformat()


def capture(*command):
    try:
        return subprocess.check_output(command, stderr=subprocess.DEVNULL, text=True, timeout=3).strip()
    except (OSError, subprocess.SubprocessError):
        return None


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n', encoding='utf-8')


def slug(value):
    return re.sub(r'[^a-zA-Z0-9_-]+', '-', value).strip('-') or 'unknown'


def cpu_times():
    try:
        with open('/proc/stat', encoding='ascii') as file:
            fields = [int(value) for value in file.readline().split()[1:9]]
        return sum(fields), fields[3] + fields[4]
    except (OSError, ValueError, IndexError):
        return None


def ram():
    try:
        lines = Path('/proc/meminfo').read_text().splitlines()
        values = {line.split(':')[0]: int(line.split()[1]) for line in lines}
        return values['MemTotal'] / 1024, (values['MemTotal'] - values['MemAvailable']) / 1024
    except (OSError, ValueError, KeyError, IndexError):
        return None, None


GPU_QUERY = (
    'nvidia-smi', '--query-gpu=index,name,utilization.gpu,memory.total,memory.used',
    '--format=csv,noheader,nounits',
)


def number(value):
    try:
        parsed = float(value)
        return parsed if math.isfinite(parsed) else None
    except (TypeError, ValueError):
        return None


def samples(start, previous_cpu):
    current_cpu = cpu_times()
    cpu = None
    if previous_cpu and current_cpu and current_cpu[0] > previous_cpu[0]:
        ticks = current_cpu[0] - previous_cpu[0]
        cpu = 100 * (1 - (current_cpu[1] - previous_cpu[1]) / ticks)
    total, used = ram()
    gpu_rows = [next(csv.reader([line], skipinitialspace=True)) for line in (capture(*GPU_QUERY) or '').splitlines()]
    resource_rows = [
        {'gpu_index': gpu[0], 'gpu_name': gpu[1], 'gpu_pct': number(gpu[2]),
         'vram_total_mib': number(gpu[3]), 'vram_used_mib': number(gpu[4])}
        for gpu in gpu_rows if len(gpu) == 5
    ] or [{}]
    for row in resource_rows:
        row.update(timestamp=now(), wall_s=round(time.monotonic() - start, 3), cpu_pct=cpu,
                   ram_total_mib=total, ram_used_mib=used)
    return resource_rows, current_cpu


RESOURCE_FIELDS = (
    'timestamp', 'wall_s', 'cpu_pct', 'ram_total_mib', 'ram_used_mib', 'gpu_index',
    'gpu_name', 'gpu_pct', 'vram_total_mib', 'vram_used_mib',
)


def rebuild_index(root):
    root.mkdir(parents=True, exist_ok=True)
    fields = ('run_id', 'experiment', 'host', 'started', 'finished', 'branch', 'commit',
              'issue', 'status', 'exit_code', 'storage', 'bytes', 'path')
    # A local index can always be rebuilt after merging independent run folders.
    try:
        with tempfile.NamedTemporaryFile(mode='w', newline='', encoding='utf-8', dir=root, delete=False) as file:
            temp = Path(file.name)
            writer = csv.DictWriter(file, fields, extrasaction='ignore', lineterminator=chr(10))
            writer.writeheader()
            for path in sorted(root.glob('*/run_*/metadata.json')):
                meta = json.loads(path.read_text(encoding='utf-8'))
                if 'run_id' in meta:
                    writer.writerow({**meta, 'path': str(path.parent.relative_to(root))})
        temp.replace(root / 'experiment_index.csv')
    finally:
        if 'temp' in locals():
            temp.unlink(missing_ok=True)


def generate_plots(run, x, fields):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    source = run / 'measurements.csv'
    using_resources = not source.is_file()
    source = run / 'resources.csv' if using_resources else source
    with source.open(newline='', encoding='utf-8') as file:
        rows = list(csv.DictReader(file))
    if not rows:
        return
    if using_resources:
        x, fields = 'wall_s', ['cpu_pct', 'ram_used_mib', 'gpu_pct', 'vram_used_mib']
        group_field = 'gpu_index'
    else:
        group_field = next((key for key in ('series', 'lift', 'robot') if key in rows[0]), None)
        fields = fields or [key for key in rows[0] if key != x and any(number(row[key]) is not None for row in rows)]
    series = {}
    for row in rows:
        group = row.get(group_field) or 'measurement'
        for key in fields:
            xv, yv = number(row.get(x)), number(row.get(key))
            if xv is not None and yv is not None:
                series.setdefault(key, {}).setdefault(group, []).append((xv, yv))
    if not series:
        return
    figures = run / 'figures'
    figures.mkdir(exist_ok=True)
    fig, axes = plt.subplots(len(series), 1, figsize=(10, 2.7 * len(series)), squeeze=False)
    for ax, (key, groups) in zip(axes[:, 0], series.items()):
        for group, points in groups.items():
            ax.plot(*zip(*points), marker='.', label=f'{group} (n={len(points)})')
        ax.set(xlabel=x, ylabel=key)
        ax.legend()
        ax.grid(alpha=0.25)
    fig.suptitle(run.name)
    fig.tight_layout()
    for extension in ('png', 'svg'):
        fig.savefig(figures / f'measurements.{extension}', dpi=300)
    plt.close(fig)


def execute(args, run, metadata):
    with (run / 'logs' / 'stdout-stderr.log').open('wb') as log, (run / 'resources.csv').open('w', newline='') as data:
        writer = csv.DictWriter(data, RESOURCE_FIELDS)
        writer.writeheader()
        start, previous_cpu = time.monotonic(), cpu_times()
        env = {**os.environ, 'EXPERIMENT_RUN_ID': run.name, 'EXPERIMENT_RUN_DIR': str(run)}
        try:
            process = subprocess.Popen(args.command, stdout=log, stderr=subprocess.STDOUT, env=env)
        except OSError as exc:
            log.write(f'{exc}\n'.encode())
            return 127
        try:
            while True:
                rows, previous_cpu = samples(start, previous_cpu)
                writer.writerows(rows)
                data.flush()
                try:
                    return process.wait(timeout=args.interval)
                except subprocess.TimeoutExpired:
                    continue
        except KeyboardInterrupt:
            try:
                return process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.terminate()
                return process.wait()
        finally:
            metadata['wall_elapsed_s'] = round(time.monotonic() - start, 3)


def run_command(args):
    host = socket.gethostname()
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    experiment = slug(args.experiment)
    run = args.output.resolve() / experiment / f'run_{stamp}_{slug(host)}_{experiment}_{uuid4().hex[:8]}'
    run.mkdir(parents=True, mode=0o700)
    (run / 'logs').mkdir()
    print(run, flush=True)
    dirty = capture('git', '--no-optional-locks', 'status', '--porcelain')
    metadata = {
        'run_id': run.name, 'experiment': experiment, 'host': host, 'platform': platform.platform(),
        'cpu_count': os.cpu_count(), 'cpu_model': next((line.split(':', 1)[-1].strip() for line in
            Path('/proc/cpuinfo').read_text().splitlines() if line.startswith('model name')), None)
            if Path('/proc/cpuinfo').is_file() else None,
        'ram_mib': ram()[0], 'gpu': capture(*GPU_QUERY),
        'ros_distro': os.environ.get('ROS_DISTRO'), 'ros_domain_id': os.environ.get('ROS_DOMAIN_ID'),
        'rmw': os.environ.get('RMW_IMPLEMENTATION'), 'isaac_version': args.isaac_version,
        'branch': capture('git', 'branch', '--show-current'), 'commit': capture('git', 'rev-parse', 'HEAD'),
        'dirty': bool(dirty) if dirty is not None else None, 'dirty_paths': dirty,
        'issue': args.issue, 'purpose': args.purpose, 'hypothesis': args.hypothesis,
        'condition': args.condition, 'command': args.command, 'cwd': str(Path.cwd()),
        'started': now(), 'sampling_interval_s': args.interval, 'storage': args.storage,
    }
    write_json(run / 'metadata.json', metadata)
    (run / 'commands.sh').write_text('#!/usr/bin/env bash\n' + shlex.join(args.command) + '\n')
    artifact_errors = []
    for source in args.config:
        config = run / 'config'
        config.mkdir(exist_ok=True)
        try:
            with source.open('rb') as input_file, (config / source.name).open('xb') as output:
                shutil.copyfileobj(input_file, output)
        except OSError as exc:
            artifact_errors.append(str(exc))

    result = execute(args, run, metadata)
    metadata.update(finished=now(), exit_code=result, status='PASS' if result == 0 else 'FAIL')
    for source in args.log:
        try:
            with source.open('rb') as input_file, (run / 'logs' / source.name).open('xb') as output:
                shutil.copyfileobj(input_file, output)
        except OSError as exc:
            artifact_errors.append(str(exc))
    try:
        generate_plots(run, args.x, args.y)
    except (ImportError, OSError, ValueError) as exc:
        artifact_errors.append(f'그래프 생성: {exc}')
    if (run / 'measurements.csv').exists():
        with (run / 'measurements.csv').open(newline='', encoding='utf-8') as file:
            write_json(run / 'measurements.json', list(csv.DictReader(file)))
    write_json(run / 'summary.json', {
        'exit_code': result, 'status': metadata['status'], 'artifact_errors': artifact_errors,
        'wall_elapsed_s': metadata.get('wall_elapsed_s'),
    })
    report = f"""# {metadata['run_id']}

## 목적과 조건

- 목적 | {args.purpose or 'N/A'}
- 가설 | {args.hypothesis or 'N/A'}
- 구성 | {args.condition or 'N/A'}
- 관련 이슈 | {args.issue or 'N/A'}
- Git | {metadata['branch']} / {metadata['commit']}
- 환경 | {host} · {metadata['platform']}

## 실행과 관측

```bash
{shlex.join(args.command)}
```

- 시작 / 종료 | {metadata['started']} / {metadata['finished']}
- 명령 종료 결과 | {metadata['status']} ({result})
- 원본 로그 | [stdout/stderr](logs/stdout-stderr.log)
- 시스템 측정값 | [CSV](resources.csv)
- 환경과 재현 조건 | [메타데이터](metadata.json)
- 산출물 오류 | {', '.join(artifact_errors) or '없음'}

## 해석과 재현

[실행 명령](commands.sh)과 메타데이터의 환경을 사용한다.
명령 종료 결과를 기준으로 표시했다. 검증 기준별 판정, 원인, 미측정 지표,
이전 Run과의 비교는 실행 담당자가 실제 로그와 측정에 근거해 보완한다.
"""
    if (run / 'figures' / 'measurements.png').is_file():
        report += '\n![실측 그래프](figures/measurements.png)\n'
    (run / 'report.md').write_text(report, encoding='utf-8')
    metadata['bytes'] = sum(path.stat().st_size for path in run.rglob('*') if path.is_file())
    write_json(run / 'metadata.json', metadata)
    rebuild_index(args.output)
    return result if result >= 0 else 128 - result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    run = sub.add_parser('run')
    for command in (run, sub.add_parser('index')):
        command.add_argument('--output', type=Path, default=Path('experiments'))
    for key in ('experiment', 'issue', 'purpose', 'hypothesis', 'condition', 'isaac-version'):
        run.add_argument(f'--{key}', required=key == 'experiment')
    run.add_argument('--storage', default='local')
    run.add_argument('--config', type=Path, action='append', default=[])
    run.add_argument('--log', type=Path, action='append', default=[])
    run.add_argument('--interval', type=float, default=1.0)
    run.add_argument('--x', default='wall_s')
    run.add_argument('--y', action='append')
    run.add_argument('command', nargs=argparse.REMAINDER)
    plot = sub.add_parser('plot')
    plot.add_argument('run', type=Path)
    plot.add_argument('--x', default='wall_s')
    plot.add_argument('--y', action='append')
    args = parser.parse_args()
    if args.action == 'index':
        rebuild_index(args.output)
        return 0
    if args.action == 'plot':
        generate_plots(args.run, args.x, args.y)
        return 0
    if args.command[:1] == ['--']:
        del args.command[0]
    if not args.command or not math.isfinite(args.interval) or args.interval <= 0:
        run.error('pass a command after -- and a positive sampling interval')
    return run_command(args)


if __name__ == '__main__':
    sys.exit(main())
