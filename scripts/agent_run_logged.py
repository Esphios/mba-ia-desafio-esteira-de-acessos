#!/usr/bin/env python3
"""Execute argv sem shell, preserve log externo e mostre apenas uma cauda limitada."""
import argparse
from pathlib import Path
import subprocess
import sys
import time


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--log', type=Path, required=True)
    p.add_argument('--timeout', type=float, default=600)
    p.add_argument('--tail-bytes', type=int, default=4000)
    p.add_argument('command', nargs=argparse.REMAINDER)
    a = p.parse_args()
    cmd = a.command[1:] if a.command[:1] == ['--'] else a.command
    if not cmd or not 0 <= a.tail_bytes <= 16000 or not 0 < a.timeout <= 86400:
        p.error('argv, timeout ou tail-bytes inválido')
    root = Path(subprocess.check_output(['git', 'rev-parse', '--show-toplevel'], text=True).strip()).resolve()
    log = a.log.resolve()
    if log.is_relative_to(root):
        p.error('log deve ficar fora do checkout')
    log.parent.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    with log.open('xb') as out:
        try:
            result = subprocess.run(cmd, stdout=out, stderr=subprocess.STDOUT, timeout=a.timeout, shell=False)
            code = result.returncode
        except subprocess.TimeoutExpired:
            code = 124
            out.write(b'\nRUNNER TIMEOUT (processo direto encerrado; confira descendentes)\n')
        except OSError as exc:
            code = 127
            out.write(str(exc).encode('utf-8', 'replace'))
    print(f'exit={code} duration={time.monotonic()-start:.1f}s bytes={log.stat().st_size} log={log}')
    if code and a.tail_bytes:
        with log.open('rb') as f:
            f.seek(max(0, log.stat().st_size-a.tail_bytes))
            print(f.read().decode('utf-8', 'replace'))
    return code if code >= 0 else 128-code

if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f'BLOCKED: {exc}', file=sys.stderr)
        sys.exit(1)
