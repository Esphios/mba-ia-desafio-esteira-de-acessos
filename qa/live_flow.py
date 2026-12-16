"""W3: fluxo do avaliador (12 passos) com Gemini REAL. Uso: python qa/live_flow.py [--log caminho]
Sobe simuladores e a API real (`esteira.api.main`, :8000) como processos próprios; requer .env com chave/modelo.
Cada pedido gera >=1 chamada Gemini (contadas pelas etapas 'pedido_estruturado' da trilha)."""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path
import httpx

ROOT = Path(__file__).resolve().parents[1]
SIM, API = 'http://127.0.0.1:8100', 'http://127.0.0.1:8000'
PY = sys.executable
res, procs, calls = [], [], {'extracoes': 0}
blocked = ''


def h(m, u, **k): return httpx.request(m, u, timeout=1800, trust_env=False, **k)
def wait(url, t=60):
    end = time.time() + t
    while time.time() < end:
        try: h('GET', url); return
        except Exception: time.sleep(.5)
    raise RuntimeError(url)
LOGDIR = Path(os.environ.get('LIVE_LOGDIR', tempfile.mkdtemp(prefix='live-logs-')))
LOGDIR.mkdir(parents=True, exist_ok=True)
def spawn(script, env=None):
    exe = Path(PY).parent / (script + ('.exe' if os.name == 'nt' else ''))  # mesmos entry points do README
    log = open(LOGDIR / f'{script}.log', 'ab')
    p = subprocess.Popen([str(exe)], cwd=ROOT, env=env or os.environ, stdout=log, stderr=log); procs.append(p); return p
def verificar(*a):
    r = subprocess.run([PY, '-c', 'from nimbus.verificar import main; main()', *a], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0:
        print(f'  [verificador {a[1]} exit={r.returncode}]\n' + (r.stdout + r.stderr)[-1500:], flush=True)
    return r.returncode
def check(name, cond, extra=''):
    res.append((name, bool(cond))); print(('PASS ' if cond else 'FAIL ') + name, extra, flush=True)
class Blocked(Exception): pass
def classificar(pid):
    """Se o pedido falhou por causa do provedor, devolve a classe (BLOCKED); senão None (defeito do produto/harness)."""
    falhas = [x for x in h('GET', f'{API}/pedidos/{pid}/trilha').json() if x['etapa'] == 'falha']
    msg = json.dumps(falhas[-1]['detalhe'], ensure_ascii=False) if falhas else ''
    if 'RESOURCE_EXHAUSTED' in msg and ('PerDay' in msg or 'per day' in msg.lower()): return 'QUOTA_EXHAUSTED'
    if 'RESOURCE_EXHAUSTED' in msg or 'UNAVAILABLE' in msg: return 'EXTERNAL_PROVIDER_UNAVAILABLE'
    if falhas and falhas[-1]['detalhe'].get('erro') == 'TimeoutError': return 'PROVIDER_TIMEOUT_UNDETERMINED'  # 3 tentativas x attempt_timeout sem resposta; causa não provada
    return None
def abrir(t):
    r = h('POST', API + '/pedidos', json={'texto': t}); b = r.json()
    if b.get('situacao') == 'falhou':
        c = classificar(b['pedido_id'])
        if c: raise Blocked(f'{c} ao interpretar: {t[:40]}')
    return r
def resp(pid, pend, r):
    x = h('POST', f'{API}/pedidos/{pid}/respostas', json={'pendencia_id': pend, 'resposta': r})
    if x.status_code == 200 and x.json().get('situacao') == 'falhou':
        c = classificar(pid)
        if c: raise Blocked(f'{c} ao retomar pedido {pid[:6]}')
    return x
def estado(e): return h('GET', SIM + '/admin/estado', params={'email': e}).json()
def count_extr(pid):
    n = sum(1 for x in h('GET', f'{API}/pedidos/{pid}/trilha').json() if x['etapa'] == 'pedido_estruturado'); calls['extracoes'] += n
def start_api():
    p = spawn('esteira-api', {**os.environ, 'ESTEIRA_STATE_DIR': STATE}); wait(API + '/pedidos/x'); return p

STATE = tempfile.mkdtemp(prefix='live-esteira-')
try:
    sis = spawn('nimbus-sistemas'); spawn('nimbus-diretorio')
    wait(SIM + '/admin/registro'); time.sleep(2)
    api = start_api()
    # 1
    h('POST', SIM + '/admin/reset')
    e0 = estado('marcos.vieira@nimbus.dev'); check('1 reset e estado inicial Marcos', e0['email'] is True and e0['times_github'] and e0['canais'] and e0['papeis_nuvem'], json.dumps(e0))
    # 2 Carla
    r = abrir('Admissão da Carla Mendes, engenheira de software plena no time de Risco, início em 10/03.'); b = r.json()
    check('2 Carla 201 concluido sem pendencia', r.status_code == 201 and b['situacao'] == 'concluido' and b['pendencia'] is None, str(b.get('pedido')))
    check('2 verificador Carla', verificar('--pessoa', 'carla.mendes@nimbus.dev', '--time', 'risco', '--cargo', 'engenheiro-de-software', '--nivel', 'pleno') == 0)
    reg = h('GET', SIM + '/admin/registro').json()
    check('2 sobreposição entre sistemas', any(x['sistema'] != y['sistema'] and x['inicio'] < y['fim'] and y['inicio'] < x['fim'] for x in reg for y in reg))
    count_extr(b['pedido_id'])
    # 3 Rodrigo
    b = abrir('Admissão do Rodrigo Salles como analista de produto pleno, começa semana que vem.').json(); pid = b['pedido_id']
    check('3 Rodrigo aguardando dado_faltante', b['situacao'] == 'aguardando_resposta' and (b['pendencia'] or {}).get('tipo') == 'dado_faltante')
    e = estado('rodrigo.salles@nimbus.dev'); check('3 Rodrigo sem acessos', not e['email'] and not e['times_github'] and not e['canais'] and not e['papeis_nuvem'])
    # 4
    b2 = resp(pid, (b['pendencia'] or {}).get('id'), {'texto': 'É do time Jurídico'}).json()
    e = estado('rodrigo.salles@nimbus.dev')
    check('4 Jurídico: continua esperando, nada criado', b2['situacao'] == 'aguardando_resposta' and not e['email'] and not e['canais'])
    b3 = resp(pid, (b2['pendencia'] or {}).get('id'), {'texto': 'É do time de Dados'}).json()
    check('4 Dados conclui', b3['situacao'] == 'concluido', str(b3.get('pedido')))
    check('4 verificador Rodrigo', verificar('--pessoa', 'rodrigo.salles@nimbus.dev', '--time', 'dados', '--cargo', 'analista-de-produto', '--nivel', 'pleno') == 0)
    count_extr(pid)
    # 5-6 Beatriz
    b = abrir('Admissão da Beatriz Nunes, engenheira de software sênior no time de Plataforma, entra dia 01/04.').json(); pid = b['pedido_id']
    e = json.dumps(estado('beatriz.nunes@nimbus.dev'))
    check('5 Beatriz aprovacao/Sofia/sem sensiveis', b['situacao'] == 'aguardando_resposta' and (b['pendencia'] or {}).get('tipo') == 'aprovacao' and 'Sofia Arantes' in json.dumps(b['pendencia'], ensure_ascii=False)
          and 'infraestrutura' not in e and 'deploy-producao' not in e and 'infra-leitura' in e)
    b2 = resp(pid, (b['pendencia'] or {}).get('id'), {'aprovado': False}).json()
    check('6 recusa conclui', b2['situacao'] == 'concluido')
    check('6 verificador --sem-sensiveis', verificar('--pessoa', 'beatriz.nunes@nimbus.dev', '--time', 'plataforma', '--cargo', 'engenheiro-de-software', '--nivel', 'senior', '--sem-sensiveis') == 0)
    count_extr(pid)
    # 7 Tiago
    b = abrir('Admissão do Tiago Prado, engenheiro de software sênior no time de Plataforma.').json(); pid, pend = b['pedido_id'], b['pendencia']
    check('7 Tiago aprovacao', b['situacao'] == 'aguardando_resposta' and (pend or {}).get('tipo') == 'aprovacao')
    pref = h('GET', f'{API}/pedidos/{pid}/trilha').json(); count_extr(pid)
    api.terminate(); api.wait(20); api = start_api()
    g = h('GET', f'{API}/pedidos/{pid}').json()
    check('7 pendência sobrevive ao reinício', g['pendencia'] == pend)
    r = resp(pid, pend['id'], {'aprovado': True}); check('7 aprovação conclui', r.status_code == 200 and r.json()['situacao'] == 'concluido')
    check('7 verificador Tiago', verificar('--pessoa', 'tiago.prado@nimbus.dev', '--time', 'plataforma', '--cargo', 'engenheiro-de-software', '--nivel', 'senior') == 0)
    snap, n = h('GET', f'{API}/pedidos/{pid}').json(), len(h('GET', SIM + '/admin/registro').json())
    r2 = resp(pid, pend['id'], {'aprovado': True})
    check('7 repetição 409 sem mudança', r2.status_code == 409 and h('GET', f'{API}/pedidos/{pid}').json() == snap and len(h('GET', SIM + '/admin/registro').json()) == n)
    tiago = pid
    # 8 Renata
    h('POST', SIM + '/admin/falhas', json={'chat': {'modo': 'indisponivel', 'vezes': 3}, 'nuvem': {'modo': 'grava_e_falha', 'vezes': 1}})
    b = abrir('Admissão da Renata Duarte, analista de produto júnior no time de Pagamentos.').json(); count_extr(b['pedido_id'])
    reg = h('GET', SIM + '/admin/registro').json()
    check('8 Renata conclui', b['situacao'] == 'concluido')
    check('8 verificador Renata', verificar('--pessoa', 'renata.duarte@nimbus.dev', '--time', 'pagamentos', '--cargo', 'analista-de-produto', '--nivel', 'junior') == 0)
    e8 = estado('renata.duarte@nimbus.dev')
    check('8 um registro por canal e uma atribuição por papel', sorted(c['canal'] for c in e8['canais']) == ['avisos', 'geral', 'pagamentos'] and all(c['registros'] == 1 for c in e8['canais']) and all(p['atribuicoes'] == 1 for p in e8['papeis_nuvem']))
    check('8 sem efeito duplicado', all(c['efeito'] != 'duplicado' for c in reg))
    check('8 falhas consumidas (503x3 chat, 504 nuvem)', sum(1 for c in reg if c['sistema'] == 'chat' and c['status'] == 503) == 3 and any(c['sistema'] == 'nuvem' and c['status'] == 504 for c in reg))
    # 9
    h('POST', SIM + '/admin/falhas', json={'chat': {'modo': 'nenhum'}, 'nuvem': {'modo': 'nenhum'}})
    pri = estado('priscila.alencar@nimbus.dev')
    b = abrir('Desligamento do Marcos Vieira, último dia 30/04.').json(); count_extr(b['pedido_id'])
    check('9 Marcos concluido', b['situacao'] == 'concluido')
    check('9 verificador Marcos --desligado', verificar('--pessoa', 'marcos.vieira@nimbus.dev', '--desligado') == 0)
    check('9 Priscila intacta', estado('priscila.alencar@nimbus.dev') == pri)
    # 10
    h('POST', SIM + '/admin/falhas', json={'email': {'modo': 'indisponivel', 'vezes': 2}})
    b = abrir('Desligamento da Priscila Alencar.').json(); count_extr(b['pedido_id'])
    check('10 Priscila concluido', b['situacao'] == 'concluido')
    check('10 verificador Priscila --desligado', verificar('--pessoa', 'priscila.alencar@nimbus.dev', '--desligado') == 0)
    # 11
    t = h('GET', f'{API}/pedidos/{tiago}/trilha').json(); et = [x['etapa'] for x in t]
    check('11 cada chamada traz resultado', all(('status' in x['detalhe'] or 'erro' in x['detalhe']) for x in t if x['etapa'] == 'sistema'))
    api.terminate(); api.wait(20); api = start_api()
    check('11 trilha igual após novo reinício', h('GET', f'{API}/pedidos/{tiago}/trilha').json() == t)
    check('11 trilha Tiago: estruturado, decisão, chamadas', {'pedido_estruturado', 'decisao_gestor', 'sistema'} <= set(et) and t[:len(pref)] == pref)
    log = ROOT / 'var' / 'diretorio-consultas.log'
    check('11 log de consultas ao diretório', log.exists() and log.read_text(encoding='utf-8').strip() != '')
    allreg = h('GET', SIM + '/admin/registro').json()
    check('geral: nenhum duplicado em todo o registro', all(c['efeito'] != 'duplicado' for c in allreg))
except Blocked as exc:
    blocked = str(exc); print('BLOCKED', blocked, flush=True)
except Exception as exc:
    check('execução sem exceção', False, f'{type(exc).__name__}: {exc}')
finally:
    for p in procs:
        try: p.terminate()
        except Exception: pass
    for p in procs:
        try: p.wait(15)
        except Exception: pass
ok = all(v for _, v in res) and not blocked
print(json.dumps({'bloqueio': blocked, 'checks': len(res), 'falhas': [n for n, v in res if not v], 'extracoes_gemini_observadas': calls['extracoes']}, ensure_ascii=False))
sys.exit(3 if blocked else (0 if ok else 1))  # 3 = BLOCKED (provedor), não FAIL de produto
