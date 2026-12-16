"""INV1-INV4 + AC08, determinísticos (FakeInterpreter)."""
import json
from pathlib import Path
from conftest import sim, verificar, ROOT
from test_characterization import estado, registro

def J(**k): return '@json ' + json.dumps(k)

def test_ac08_consultas_mcp_logadas(api):
    log = ROOT / 'var' / 'diretorio-consultas.log'
    n = len(log.read_text(encoding='utf-8').splitlines()) if log.exists() else 0
    api.abrir(J(tipo='admissao', pessoa='Ana Souza', time='risco', cargo='engenheiro-de-software', nivel='junior'))
    assert len(log.read_text(encoding='utf-8').splitlines()) > n

def test_inv2_campos_invalidos_perguntam_sem_escrever(api):
    for kw, campo in [(dict(time='inexistente', cargo='engenheiro-de-software', nivel='pleno'), 'time'),
                      (dict(time='risco', cargo='astronauta', nivel='pleno'), 'cargo'),
                      (dict(time='risco', cargo='engenheiro-de-software', nivel='supremo'), 'nivel'),
                      (dict(time=None, cargo=None, nivel=None), 'time')]:
        b = api.abrir(J(tipo='admissao', pessoa='Ana Souza', **kw)).json()
        assert b['situacao'] == 'aguardando_resposta' and b['pendencia']['tipo'] == 'dado_faltante', (kw, b)
        assert b['pendencia'].get('campo', campo) == campo
    assert registro() == []
    b = api.abrir(J(tipo='admissao', pessoa=None, time='risco', cargo='engenheiro-de-software', nivel='pleno')).json()
    assert b['situacao'] == 'aguardando_resposta'
    b = api.abrir(J(tipo='desligamento', pessoa='Fulano Inexistente')).json()
    assert b['situacao'] == 'aguardando_resposta'
    assert registro() == []

def test_inv1_schema_do_modelo_rejeita_recursos():
    import pytest
    from pydantic import ValidationError
    from esteira.interpreter import Extracted
    with pytest.raises(ValidationError):
        Extracted.model_validate({'tipo': 'admissao', 'pessoa': 'A B', 'recursos': ['deploy-producao']})
    assert 'recursos' not in Extracted.model_fields and 'acessos' not in Extracted.model_fields

def test_inv1_modelo_nao_escolhe_recurso(api):
    b = api.abrir('@json ' + json.dumps(dict(tipo='admissao', pessoa='Ana Souza', time='risco', cargo='engenheiro-de-software',
                                             nivel='junior', recursos=['deploy-producao']))).json()
    assert b['situacao'] == 'concluido'
    assert 'deploy-producao' not in str(estado('ana.souza@nimbus.dev'))
    assert verificar('--pessoa', 'ana.souza@nimbus.dev', '--time', 'risco', '--cargo', 'engenheiro-de-software', '--nivel', 'junior') == 0

def test_inv3_grava_e_falha_em_todos_e_remocoes(api):
    sim('POST', '/admin/falhas', json={s: {'modo': 'grava_e_falha', 'vezes': 2} for s in ('email', 'github', 'chat', 'nuvem')})
    b = api.abrir('Admissão do Tiago Prado, engenheiro de software sênior no time de Plataforma.').json()
    b = api.responder(b['pedido_id'], b['pendencia']['id'], {'aprovado': True}).json()
    assert b['situacao'] == 'concluido', b
    reg = registro(); assert all(c['efeito'] != 'duplicado' for c in reg)
    assert sum(1 for c in reg if c['status'] == 504) >= 4  # falhas aplicadas de fato
    assert verificar('--pessoa', 'tiago.prado@nimbus.dev', '--time', 'plataforma', '--cargo', 'engenheiro-de-software', '--nivel', 'senior') == 0
    sim('POST', '/admin/falhas', json={s: {'modo': 'grava_e_falha', 'vezes': 2} for s in ('email', 'github', 'chat', 'nuvem')})
    b = api.abrir('Desligamento do Marcos Vieira.').json(); assert b['situacao'] == 'concluido', b
    assert verificar('--pessoa', 'marcos.vieira@nimbus.dev', '--desligado') == 0
    assert 'infraestrutura' in str(estado('tiago.prado@nimbus.dev'))  # terceiro intacto

def test_inv3_lento_dentro_do_contrato(api):
    sim('POST', '/admin/falhas', json={'nuvem': {'modo': 'lento', 'vezes': 2}, 'chat': {'modo': 'lento', 'vezes': 2}})
    b = api.abrir('Admissão da Renata Duarte, analista de produto júnior no time de Pagamentos.').json()
    assert b['situacao'] == 'concluido'
    assert all(c['efeito'] != 'duplicado' for c in registro())
    assert verificar('--pessoa', 'renata.duarte@nimbus.dev', '--time', 'pagamentos', '--cargo', 'analista-de-produto', '--nivel', 'junior') == 0

def test_inv4_respostas_invalidas(api):
    b = api.abrir('Admissão da Beatriz Nunes, engenheira de software sênior no time de Plataforma.').json()
    pid, pend = b['pedido_id'], b['pendencia']['id']
    snap, n = api.get(pid).json(), len(registro())
    for resp in ({'aprovado': 'true'}, {}, {'texto': 'sim'}):
        assert api.responder(pid, pend, resp).status_code == 422  # contrato só define 409 para pendência; 422 é validação de corpo (desvio documentado)
    assert api.responder(pid, 'errada', {'aprovado': True}).status_code == 409
    assert api.get(pid).json() == snap and len(registro()) == n
    assert api.responder(pid, pend, {'aprovado': False}).json()['situacao'] == 'concluido'
