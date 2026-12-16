#!/usr/bin/env python3
"""Gate test-first local. Python 3.11+, Git. Execute apenas comandos de confiança."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys


def git(*args):
    return subprocess.check_output(['git', *args], stderr=subprocess.PIPE).decode('utf-8').strip()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def paths(value, label):
    require(isinstance(value, list) and all(isinstance(x, str) for x in value), f'{label}: lista de caminhos esperada')
    for x in value:
        p = PurePosixPath(x)
        require(x and x not in ('.', '..') and not p.is_absolute() and '..' not in p.parts and '\\' not in x and ':' not in x and not x.startswith('-'), f'caminho inválido: {x}')
    return value


def covered(path, prefixes):
    return any(path == p.rstrip('/') or path.startswith(p.rstrip('/') + '/') for p in prefixes)


def changed(a, b):
    return subprocess.check_output(['git', 'diff', '--no-renames', '--name-only', '-z', a, b, '--']).decode('utf-8').split('\0')[:-1]


def ancestor(a, b):
    return subprocess.run(['git', 'merge-base', '--is-ancestor', a, b]).returncode == 0


def clean():
    return not git('status', '--porcelain', '--untracked-files=all')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('phase', choices=['red', 'green', 'verify'])
    p.add_argument('--manifest', required=True, type=Path)
    p.add_argument('--evidence', required=True, type=Path, help='pasta fora do repositório')
    p.add_argument('--base', help='SHA da baseline aprovada; obrigatório para RED')
    a = p.parse_args()
    root = Path(git('rev-parse', '--show-toplevel')).resolve()
    require(Path.cwd().resolve() == root, 'execute na raiz do repositório')
    ev = a.evidence.resolve()
    require(not ev.is_relative_to(root), 'evidência deve ficar fora do repositório')
    manifest = a.manifest.resolve()
    require(manifest.is_relative_to(root), 'manifesto deve estar no repositório')
    rel = manifest.relative_to(root).as_posix()
    git('ls-files', '--error-unmatch', '--', rel)
    raw = manifest.read_bytes()
    m = json.loads(raw)
    specs = paths(m['spec_paths'], 'spec_paths')
    tests = paths(m['test_paths'], 'test_paths')
    support = paths(m.get('support_paths', []), 'support_paths')
    require(specs and tests, 'spec_paths e test_paths não podem ser vazios')
    protected = specs + tests + support + [rel]
    for path in protected:
        require(bool(git('ls-files', '--', path)), f'caminho não rastreado: {path}')
    cmd = m['command']
    require(isinstance(cmd, list) and cmd and all(isinstance(x, str) and x for x in cmd), 'command deve ser argv não vazio')
    codes = m.get('red_exit_codes', [1])
    require(isinstance(codes, list) and codes and all(type(x) is int and 1 <= x <= 125 for x in codes), 'red_exit_codes inválido')
    pattern = re.compile(m['red_pattern'], re.MULTILINE)
    require(not pattern.search(''), 'red_pattern não pode aceitar texto vazio')
    sha = git('rev-parse', 'HEAD')
    require(clean(), 'worktree deve estar limpa, inclusive arquivos não rastreados')
    def load(phase):
        record = json.loads((ev / f'{phase}.json').read_text(encoding='utf-8'))
        log = (ev / f'{phase}.log').read_bytes()
        require(record['phase'] == phase and record['manifest_sha256'] == digest(raw) and record['command'] == cmd and record['log_sha256'] == digest(log), f'evidência {phase} divergente')
        if phase == 'red':
            require(record['exit_code'] in codes and pattern.search(log.decode('utf-8', 'replace')), 'RED inválido')
        else:
            require(record['exit_code'] == 0, 'GREEN inválido')
        return record
    def validate_red(record):
        base, red = record['base'], record['sha']
        require(base != red and ancestor(base, red), 'RED não descende da baseline')
        delta = changed(base, red)
        require(any(covered(x, tests) for x in delta), 'nenhum teste mudou antes do RED')
        require(not any(covered(x, specs) for x in delta), 'spec mudou depois da aprovação')
        require(all(covered(x, tests + support + [rel]) for x in delta), 'RED inclui alteração fora de testes/suporte autorizado')
    def validate_green(red, green_sha):
        require(red['sha'] != green_sha and ancestor(red['sha'], green_sha), 'GREEN deve descender do RED')
        delta = changed(red['sha'], green_sha)
        require(not any(covered(x, protected) for x in delta), 'spec/testes/suporte/manifesto mudaram após RED; novo ciclo revisado obrigatório')
        require(bool(delta), 'nenhuma alteração entre RED e GREEN')
    if a.phase == 'verify':
        red, green = load('red'), load('green')
        validate_red(red)
        validate_green(red, green['sha'])
        require(green['base'] == red['base'] and sha == green['sha'], 'candidato atual não corresponde ao GREEN')
        print('PASS estrutura e integridade dos registros RED/GREEN; não prova autenticidade, intenção nem execução independente.')
        return 0
    require(not (ev / f'{a.phase}.json').exists() and not (ev / f'{a.phase}.log').exists(), 'registro existente; use nova pasta para nova tentativa')
    if a.phase == 'red':
        require(a.base and re.fullmatch(r'[0-9a-fA-F]{40}|[0-9a-fA-F]{64}', a.base), '--base deve ser SHA completo')
        base = git('rev-parse', a.base + '^{commit}')
        validate_red({'base': base, 'sha': sha})
    else:
        red = load('red')
        validate_red(red)
        validate_green(red, sha)
        base = red['base']
    ev.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, shell=False)
    log = result.stdout
    (ev / f'{a.phase}.log').write_bytes(log)
    require(clean() and git('rev-parse', 'HEAD') == sha, 'comando alterou checkout/HEAD; registro não aceito')
    accepted = result.returncode == 0 if a.phase == 'green' else result.returncode in codes and bool(pattern.search(log.decode('utf-8', 'replace')))
    require(accepted, f'{a.phase.upper()} rejeitado; examine {ev / (a.phase + ".log")}')
    record = dict(phase=a.phase, base=base, sha=sha, command=cmd, exit_code=result.returncode, manifest_sha256=digest(raw), log_sha256=digest(log))
    (ev / f'{a.phase}.json').write_text(json.dumps(record, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    print(f'PASS {a.phase.upper()} registrado em {sha}; revise o log e o motivo da falha.')
    return 0

if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, KeyError, TypeError, OSError, re.error, subprocess.CalledProcessError) as exc:
        print(f'BLOCKED: {exc}', file=sys.stderr)
        sys.exit(1)
