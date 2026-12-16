"""Verificações estáticas AC01/03/04/09/11/27 (sem rede)."""
import ast, re, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
BASE = '9acdff9c08c2ad96c88c8c4a427e42e9c7823b4e'
def git(*a): return subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True)

def test_ac01_adk_pin():
    t = (ROOT / 'pyproject.toml').read_text(encoding='utf-8')
    assert re.search(r'google-adk==2\.\d+\.\d+', t)
    assert 'google-adk==2.2.0' in t

def test_ac03_protegidas_iguais_a_base():
    assert git('diff', '--exit-code', BASE, 'HEAD', '--', 'dados/', 'nimbus/', 'testes/').returncode == 0
    assert git('status', '--porcelain', '--', 'dados', 'nimbus', 'testes').stdout.strip() == ''

def test_ac04_segredos():
    assert '.env' not in git('ls-files').stdout.split()
    assert git('check-ignore', '.env').returncode == 0
    ex = (ROOT / '.env.example').read_text(encoding='utf-8')
    assert re.search(r'^GOOGLE_API_KEY=\s*$', ex, re.M)
    tracked = git('ls-files').stdout.split('\n')
    for f in tracked:
        p = ROOT / f
        if p.suffix in ('.py', '.md', '.json', '.toml', '.example') and p.exists():
            assert not re.search(r'AIza[0-9A-Za-z_\-]{30,}', p.read_text(encoding='utf-8', errors='ignore')), f

def test_ac09_ac11_sem_nimbus_nem_diretorio_json():
    for f in (ROOT / 'esteira').glob('*.py'):
        tree = ast.parse(f.read_text(encoding='utf-8'))
        for n in ast.walk(tree):
            if isinstance(n, ast.Import): assert not any(a.name.split('.')[0] == 'nimbus' for a in n.names), f
            if isinstance(n, ast.ImportFrom): assert (n.module or '').split('.')[0] != 'nimbus', f
            if isinstance(n, ast.Constant) and isinstance(n.value, str): assert 'diretorio.json' not in n.value, f

def test_ac27_readme_secoes_e_referencias():
    t = (ROOT / 'README.md').read_text(encoding='utf-8')
    for sec in ('## Arquitetura', '## Garantias', '## Como rodar'):
        assert sec in t
    refs = re.findall(r'`((?:esteira|dados|nimbus|qa)/[\w./\-]+\.\w+)(?:::(\w+))?`', t)
    assert refs
    for path, sym in refs:
        f = ROOT / path
        assert f.exists(), path
        if sym: assert sym in f.read_text(encoding='utf-8'), (path, sym)


def test_ac01_versao_instalada():
    from importlib.metadata import version
    assert version('google-adk') == '2.2.0'


def test_ac02_smoke_esteira_api_porta_8000(tmp_path):
    """Sobe o comando documentado `esteira-api` (sem chamar Gemini) e consulta a porta 8000."""
    import os, sys, time, httpx
    env = {**os.environ, 'ESTEIRA_STATE_DIR': str(tmp_path)}
    p = subprocess.Popen([sys.executable, '-c', 'from esteira.api import main; main()'], cwd=ROOT, env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                r = httpx.get('http://localhost:8000/pedidos/inexistente', timeout=2, trust_env=False)
                assert r.status_code == 404
                return
            except httpx.TransportError:
                time.sleep(.5)
        raise AssertionError('API não respondeu em :8000')
    finally:
        p.terminate(); p.wait(15)
