"""Teste congelado FIX-W2A-TIMEOUT-CFG. Sem Gemini."""
import pytest
from esteira.interpreter import Interpreter


def test_padrao_60(monkeypatch):
    monkeypatch.delenv('ESTEIRA_ATTEMPT_TIMEOUT', raising=False)
    assert Interpreter().attempt_timeout == 60, 'AC-CFG-1: padrao deve ser 60 s'


def test_env_define(monkeypatch):
    monkeypatch.setenv('ESTEIRA_ATTEMPT_TIMEOUT', '12.5')
    assert Interpreter().attempt_timeout == 12.5, 'AC-CFG-2: env nao aplicada'


@pytest.mark.parametrize('v', ['', 'abc', '0', '-5'])
def test_env_invalida_cai_no_padrao(monkeypatch, v):
    monkeypatch.setenv('ESTEIRA_ATTEMPT_TIMEOUT', v)
    assert Interpreter().attempt_timeout == 60, 'AC-CFG-2: invalida deve cair no padrao'


def test_atribuicao_posterior(monkeypatch):
    monkeypatch.delenv('ESTEIRA_ATTEMPT_TIMEOUT', raising=False)
    i = Interpreter(); i.attempt_timeout = 0.5
    assert i.attempt_timeout == 0.5
