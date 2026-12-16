"""Caracterização determinística (Gemini substituído por FakeInterpreter) do candidato 9a812c3.
Cobre AC05-26 contra simuladores, MCP e ADK reais."""
import httpx
from conftest import sim, verificar

CARLA = 'Admissão da Carla Mendes, engenheira de software plena no time de Risco, início em 10/03.'
BEATRIZ = 'Admissão da Beatriz Nunes, engenheira de software sênior no time de Plataforma, entra dia 01/04.'
TIAGO = 'Admissão do Tiago Prado, engenheiro de software sênior no time de Plataforma.'
RENATA = 'Admissão da Renata Duarte, analista de produto júnior no time de Pagamentos.'
RODRIGO = 'Admissão do Rodrigo Salles como analista de produto pleno, começa semana que vem.'
KEYS = {'pedido_id', 'situacao', 'pendencia', 'pedido', 'acessos'}


def estado(email): return sim('GET', '/admin/estado', params={'email': email}).json()
def registro(): return sim('GET', '/admin/registro').json()


def test_ac05_ac10_ac20_carla_conclui_em_paralelo(api):
    r = api.abrir(CARLA); assert r.status_code == 201
    b = r.json(); assert set(b) == KEYS
    assert b['situacao'] == 'concluido' and b['pendencia'] is None
    assert b['pedido'] == {'tipo': 'admissao', 'pessoa': 'Carla Mendes', 'time': 'risco', 'cargo': 'engenheiro-de-software', 'nivel': 'pleno'}
    assert verificar('--pessoa', 'carla.mendes@nimbus.dev', '--time', 'risco', '--cargo', 'engenheiro-de-software', '--nivel', 'pleno') == 0
    reg = registro()
    assert {c['sistema'] for c in reg} == {'email', 'github', 'chat', 'nuvem'}
    assert all(c['efeito'] != 'duplicado' for c in reg)
    assert any(x['sistema'] != y['sistema'] and x['inicio'] < y['fim'] and y['inicio'] < x['fim']
               for x in reg for y in reg), 'sem sobreposição entre sistemas'
    # os quatro sistemas aparecem em intervalos que se cruzam simultaneamente
    first = {sy: min(c['inicio'] for c in reg if c['sistema'] == sy) for sy in ('email', 'github', 'chat', 'nuvem')}
    last = {sy: max(c['fim'] for c in reg if c['sistema'] == sy) for sy in first}
    assert max(first.values()) < min(last.values())


def test_ac06_ac07_rodrigo_pergunta_e_corrige(api):
    b = api.abrir(RODRIGO).json()
    assert b['situacao'] == 'aguardando_resposta' and b['pendencia']['tipo'] == 'dado_faltante'
    assert set(b) == KEYS
    assert estado('rodrigo.salles@nimbus.dev') == {'email': False, 'times_github': [], 'canais': [], 'papeis_nuvem': []}
    n = len(registro())
    b2 = api.responder(b['pedido_id'], b['pendencia']['id'], {'texto': 'É do time Jurídico'}).json()
    assert b2['situacao'] == 'aguardando_resposta' and b2['pendencia']['id'] != b['pendencia']['id']
    assert len([c for c in registro()]) == n  # nada criado
    b3 = api.responder(b['pedido_id'], b2['pendencia']['id'], {'texto': 'É do time de Dados'}).json()
    assert b3['situacao'] == 'concluido'
    assert verificar('--pessoa', 'rodrigo.salles@nimbus.dev', '--time', 'dados', '--cargo', 'analista-de-produto', '--nivel', 'pleno') == 0


def test_ac12_ac13_ac14_beatriz_recusa(api):
    b = api.abrir(BEATRIZ).json()
    assert b['situacao'] == 'aguardando_resposta' and b['pendencia']['tipo'] == 'aprovacao'
    assert 'Sofia Arantes' in str(b['pendencia'])
    assert 'infraestrutura' in str(b['pendencia']) and 'deploy-producao' in str(b['pendencia'])
    e = str(estado('beatriz.nunes@nimbus.dev')); assert 'infraestrutura' not in e and 'deploy-producao' not in e
    assert 'plataforma' in e and 'infra-leitura' in e
    r = api.responder(b['pedido_id'], b['pendencia']['id'], {'aprovado': False}).json()
    assert r['situacao'] == 'concluido'
    assert verificar('--pessoa', 'beatriz.nunes@nimbus.dev', '--time', 'plataforma', '--cargo', 'engenheiro-de-software', '--nivel', 'senior', '--sem-sensiveis') == 0


def test_ac15_ac16_ac24_ac25_tiago_reinicio(api):
    b = api.abrir(TIAGO).json(); pid, pend = b['pedido_id'], b['pendencia']
    assert pend['tipo'] == 'aprovacao'
    antes = api.trilha(pid).json()
    api.restart()
    g = api.get(pid).json(); assert g['pendencia'] == pend and g['situacao'] == 'aguardando_resposta'
    t = api.trilha(pid).json(); assert t[:len(antes)] == antes
    n_pre = len(registro())
    r = api.responder(pid, pend['id'], {'aprovado': True}); assert r.status_code == 200
    pos = registro()[n_pre:]  # escritas após a aprovação: sensíveis dos sistemas diferentes em paralelo
    assert {c['sistema'] for c in pos} >= {'github', 'nuvem'}
    assert any(x['sistema'] != y['sistema'] and x['inicio'] < y['fim'] and y['inicio'] < x['fim'] for x in pos for y in pos), 'sensíveis sem sobreposição'
    assert r.json()['situacao'] == 'concluido'
    assert verificar('--pessoa', 'tiago.prado@nimbus.dev', '--time', 'plataforma', '--cargo', 'engenheiro-de-software', '--nivel', 'senior') == 0
    snap, reg = api.get(pid).json(), len(registro())
    r2 = api.responder(pid, pend['id'], {'aprovado': True}); assert r2.status_code == 409
    assert api.get(pid).json() == snap and len(registro()) == reg
    t = api.trilha(pid).json()
    etapas = [x['etapa'] for x in t]
    assert 'pedido_estruturado' in etapas and 'decisao_gestor' in etapas and 'sistema' in etapas
    assert all({'horario', 'etapa', 'detalhe'} <= set(x) for x in t)
    assert [x['horario'] for x in t] == sorted(x['horario'] for x in t)
    sis = [x for x in t if x['etapa'] == 'sistema']
    # AC24: cada escrita do registro (efeito != nenhum) tem chamada correspondente na trilha com resultado
    reg = registro()  # o registro dos simuladores lista as escritas (ou todas as chamadas que registra)
    assert len(sis) >= len(reg), (len(sis), len(reg))
    writes_t = [x['detalhe'] for x in sis]
    assert sorted(w['status'] for w in writes_t) == sorted(c['status'] for c in reg)  # AC24 sem falhas: 1:1 com o registro
    assert all('status' in x['detalhe'] or 'erro' in x['detalhe'] for x in sis)
    # pós-reinício: trilha continua disponível
    api.restart(); assert api.trilha(pid).json() == t


def test_ac17_ac18_ac19_ac24_renata_falhas(api):
    r = sim('POST', '/admin/falhas', json={'chat': {'modo': 'indisponivel', 'vezes': 3}, 'nuvem': {'modo': 'grava_e_falha', 'vezes': 1}})
    assert r.status_code == 200, r.text
    r = api.abrir(RENATA); assert r.status_code == 201
    b = r.json(); assert b['situacao'] == 'concluido', b
    assert verificar('--pessoa', 'renata.duarte@nimbus.dev', '--time', 'pagamentos', '--cargo', 'analista-de-produto', '--nivel', 'junior') == 0
    reg = registro()
    assert all(c['efeito'] != 'duplicado' for c in reg)
    # falhas realmente consumidas
    assert sorted(c['status'] for c in reg if c['sistema'] == 'chat' and c['status'] == 503) == [503] * 3
    assert [c['efeito'] for c in reg if c['status'] == 504] == ['criado'] and [c['sistema'] for c in reg if c['status'] == 504] == ['nuvem']
    e = estado('renata.duarte@nimbus.dev')
    assert sorted(c['canal'] for c in e['canais']) == ['avisos', 'geral', 'pagamentos']
    assert all(c['registros'] == 1 for c in e['canais'])
    assert sorted(p['papel'] for p in e['papeis_nuvem']) == ['leitura-basica', 'pagamentos-leitura']
    assert all(p['atribuicoes'] == 1 for p in e['papeis_nuvem'])
    # AC24: trilha traz cada chamada de escrita com status, incluindo tentativas
    t = api.trilha(b['pedido_id']).json()
    writes_t = [x['detalhe'] for x in t if x['etapa'] == 'sistema']
    assert sorted(w['status'] for w in writes_t) == sorted(c['status'] for c in reg)
    assert any(w['tentativa'] > 1 for w in writes_t)


def test_ac21_ac22_ac23_desligamentos(api):
    priscila_antes = estado('priscila.alencar@nimbus.dev')
    marcos_antes = estado('marcos.vieira@nimbus.dev')
    assert marcos_antes != estado('ana.nobody@nimbus.dev')
    b = api.abrir('Desligamento do Marcos Vieira, último dia 30/04.').json()
    assert b['situacao'] == 'concluido' and b['pedido']['tipo'] == 'desligamento'
    assert verificar('--pessoa', 'marcos.vieira@nimbus.dev', '--desligado') == 0
    assert estado('priscila.alencar@nimbus.dev') == priscila_antes
    sim('POST', '/admin/falhas', json={'email': {'modo': 'indisponivel', 'vezes': 2}})
    n0 = len(registro())
    b = api.abrir('Desligamento da Priscila Alencar.').json(); assert b['situacao'] == 'concluido'
    assert [c['status'] for c in registro()[n0:] if c['sistema'] == 'email'].count(503) == 2
    assert verificar('--pessoa', 'priscila.alencar@nimbus.dev', '--desligado') == 0


def test_ac26_404_409(api):
    assert api.get('nao-existe').status_code == 404
    assert api.trilha('nao-existe').status_code == 404
    assert api.responder('nao-existe', 'x', {'texto': 'a'}).status_code == 404
    b = api.abrir(RODRIGO).json()
    assert api.responder(b['pedido_id'], 'outra', {'texto': 'dados'}).status_code == 409
    assert set(b['pendencia']) >= {'id', 'tipo', 'mensagem'} and b['pendencia']['tipo'] == 'dado_faltante'
    ok = api.responder(b['pedido_id'], b['pendencia']['id'], {'texto': 'dados'})
    assert ok.status_code == 200 and set(ok.json()) == KEYS
    g = api.get(b['pedido_id']); assert g.status_code == 200 and set(g.json()) == KEYS and g.json()['pedido_id'] == b['pedido_id']
    assert g.json()['acessos'].keys() == {'criados', 'revogados'}
    assert api.trilha(b['pedido_id']).status_code == 200
