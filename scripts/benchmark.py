#!/usr/bin/env python3
"""Local HTTP fan-out/fan-in experiment. Writes wall-clock readings, not synthesized timings.

Only Python stdlib is required. All services are local *simulators* sleeping an
intentional fixed amount; this is not a measurement of cloud production traffic.
"""
import argparse
import csv
import datetime as dt
import json
import os
import platform
import random
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen

CONDITIONS = [('S', 1), ('P4', 4), ('P8', 8)]
FIELDS = ['timestamp_utc', 'block', 'n_dependencies', 'condition', 'workers',
          'duration_ms', 'response_valid', 'expected', 'received', 'phase']


def new_server(sleep_ms):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            return

        def do_GET(self):
            try:
                if not self.path.startswith('/dependency/'):
                    self.send_error(404)
                    return
                ident = int(self.path.split('/')[-1])
                if not 0 <= ident < 32:
                    self.send_error(400)
                    return
                time.sleep(sleep_ms / 1000)
                data = json.dumps({'id': ident, 'status': 'ok', 'value': ident * 7},
                                  separators=(',', ':')).encode('utf-8')
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError):
                return

    class BenchServer(ThreadingHTTPServer):
        request_queue_size = 64  # avoid an artificial listen backlog bottleneck at 8 clients

    httpd = BenchServer(('127.0.0.1', 0), Handler)
    httpd.daemon_threads = True
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, t


def retrieve(url):
    with urlopen(url, timeout=8) as response:
        if response.status != 200:
            raise ValueError('status != 200')
        data = json.loads(response.read().decode('utf-8'))
    if data.get('status') != 'ok' or data.get('value') != 7 * data.get('id', -99):
        raise AssertionError('invalid upstream payload')
    return data


def aggregate(base_url, n, workers):
    """Identical fan-out operation; ONLY max_workers varies between conditions."""
    urls = [f'{base_url}/dependency/{i}' for i in range(n)]
    start = time.perf_counter_ns()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(retrieve, urls))
    elapsed_ms = (time.perf_counter_ns() - start) / 1_000_000
    valid = len(results) == n and sorted(r['id'] for r in results) == list(range(n))
    if not valid:
        raise AssertionError('Aggregation wrong response')
    return elapsed_ms, valid, len(results)


def commit_id():
    try:
        return subprocess.check_output(['git', 'rev-parse', '--short', 'HEAD'],
                                       text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:
        return 'unversioned_snapshot'


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', default='data/measurements.csv')
    ap.add_argument('--metadata', default='data/environment.json')
    ap.add_argument('--repetitions', type=int, default=60)
    ap.add_argument('--warmups', type=int, default=5)
    ap.add_argument('--sleep-ms', type=float, default=15.0)
    ap.add_argument('--seed', type=int, default=20261123)
    ap.add_argument('--sizes', type=int, nargs='+', default=[4, 8, 16])
    args = ap.parse_args()
    if args.repetitions < 2 or args.warmups < 0 or not args.sizes:
        ap.error('Invalid repetitions/warmups/sizes')
    if any(not 1 <= n <= 32 for n in args.sizes):
        ap.error('Supported number of dependencies: 1-32')

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    metadata_path = Path(args.metadata)
    metadata_path.parent.mkdir(parents=True, exist_ok=True)
    started = dt.datetime.now(dt.timezone.utc).isoformat()
    server, t = new_server(args.sleep_ms)
    base_url = f'http://127.0.0.1:{server.server_address[1]}'
    rows = []
    rng = random.Random(args.seed)
    try:
        for n in args.sizes:
            for name, workers in CONDITIONS:
                for warmup in range(args.warmups):
                    aggregate(base_url, n, workers)
            for block in range(1, args.repetitions + 1):
                order = list(CONDITIONS)
                rng.shuffle(order)  # interleave to counter time/order drift
                for cond, workers in order:
                    duration, valid, received = aggregate(base_url, n, workers)
                    rows.append({
                        'timestamp_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
                        'block': block, 'n_dependencies': n, 'condition': cond,
                        'workers': workers, 'duration_ms': f'{duration:.6f}',
                        'response_valid': str(valid).lower(), 'expected': n,
                        'received': received, 'phase': 'measured'
                    })
                if block % 10 == 0:
                    print(f'n={n}, block={block}/{args.repetitions}', flush=True)
    finally:
        server.shutdown()
        server.server_close()
        t.join(timeout=3)

    with out.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    env = {
        'experiment_name': 'local_fanout_fanin_bounded_workers',
        'started_utc': started, 'ended_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
        'python_version': sys.version, 'platform': platform.platform(),
        'os_cpu_count': os.cpu_count(),
        'available_cpus': len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else None,
        'cpu_model': _cpu_model(),
        'conditions': [{'name': n, 'max_workers': w} for n, w in CONDITIONS],
        'sizes': args.sizes, 'warmups_per_condition_and_size': args.warmups,
        'repetitions_per_condition_and_size': args.repetitions,
        'seed': args.seed, 'upstream_delay_ms': args.sleep_ms,
        'transport': 'HTTP over TCP loopback 127.0.0.1; one new connection per dependency',
        'server_listen_backlog': 64,
        'tool': 'Python stdlib ThreadingHTTPServer / urllib / ThreadPoolExecutor',
        'timing_point': 'perf_counter_ns around complete aggregate() including worker-pool creation',
        'correctness': 'HTTP 200 + JSON consistency + all n distinct service identifiers',
        'git_commit': commit_id(),
        'data_origin': 'Actual local run; simulated service behavior, NOT synthetic timestamps and NOT production cloud',
        'measured_rows': len(rows), 'warmup_rows_excluded': len(args.sizes) * len(CONDITIONS) * args.warmups,
        'upstream_requests_expected': sum(int(r['n_dependencies']) for r in rows) +
            sum(args.warmups * n * len(CONDITIONS) for n in args.sizes)
    }
    metadata_path.write_text(json.dumps(env, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Wrote {len(rows)} real observations to {out}', flush=True)


def _cpu_model():
    try:
        for line in Path('/proc/cpuinfo').read_text().splitlines():
            if line.lower().startswith('model name'):
                return line.split(':', 1)[1].strip()
    except OSError:
        pass
    return 'not_reported'

if __name__ == '__main__':
    main()
