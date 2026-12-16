import os, subprocess, sys, tempfile, time, shutil
from pathlib import Path
import httpx, pytest

ROOT = Path(__file__).resolve().parents[1]
SIM, MCP, API_PORT = 'http://127.0.0.1:8100', 'http://127.0.0.1:8765/mcp', 8010
PY = sys.executable


def _wait(url, ok=lambda r: True, t=40):
    end = time.time() + t
    while time.time() < end:
        try:
            if ok(httpx.get(url, timeout=2, trust_env=False)): return
        except Exception: pass
        time.sleep(.3)
    raise RuntimeError(f'timeout waiting {url}')


@pytest.fixture(scope='session')
def services():
    procs = []
    for code in ('from nimbus.sistemas import main; main()', 'from nimbus.diretorio_mcp import main; main()'):
        procs.append(subprocess.Popen([PY, '-c', code], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    try:
        _wait(SIM + '/admin/registro')
        time.sleep(2)
        yield
    finally:
        for p in procs: p.terminate()
        for p in procs: p.wait(10)


class Api:
    def __init__(self, folder): self.folder, self.proc = folder, None
    def start(self):
        env = {**os.environ, 'ESTEIRA_STATE_DIR': str(self.folder), 'PYTHONPATH': str(ROOT)}
        self.proc = subprocess.Popen([PY, str(ROOT / 'qa' / 'fake_api.py'), str(API_PORT)], cwd=ROOT, env=env,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        _wait(f'http://127.0.0.1:{API_PORT}/openapi.json')
    def stop(self):
        if self.proc: self.proc.terminate(); self.proc.wait(15); self.proc = None
    def restart(self): self.stop(); self.start()
    url = f'http://127.0.0.1:{API_PORT}'
    def req(self, m, p, **kw): return httpx.request(m, self.url + p, timeout=300, trust_env=False, **kw)
    def abrir(self, texto): return self.req('POST', '/pedidos', json={'texto': texto})
    def responder(self, pid, pend, resp): return self.req('POST', f'/pedidos/{pid}/respostas', json={'pendencia_id': pend, 'resposta': resp})
    def get(self, pid): return self.req('GET', f'/pedidos/{pid}')
    def trilha(self, pid): return self.req('GET', f'/pedidos/{pid}/trilha')


@pytest.fixture
def api(services):
    httpx.post(SIM + '/admin/reset', trust_env=False)
    folder = tempfile.mkdtemp(prefix='qa-esteira-')
    a = Api(folder); a.start()
    try: yield a
    finally:
        a.stop(); shutil.rmtree(folder, ignore_errors=True)


def sim(m, p, **kw): return httpx.request(m, SIM + p, timeout=60, trust_env=False, **kw)

def verificar(*args):
    return subprocess.run([PY, '-c', 'from nimbus.verificar import main; main()', *args], cwd=ROOT,
                          capture_output=True, text=True).returncode
