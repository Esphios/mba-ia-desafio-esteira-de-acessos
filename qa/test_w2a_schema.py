"""Teste congelado FIX-W2A-SCHEMA. Sem chamada a Gemini."""
import pytest
from google.genai import Client, _transformers as t
from esteira.interpreter import Extracted

CAMPOS = ['tipo', 'pessoa', 'time', 'cargo', 'nivel']


def _walk(x):
    if isinstance(x, dict):
        for k, v in x.items():
            yield k
            yield from _walk(v)
    elif isinstance(x, list):
        for v in x:
            yield from _walk(v)


def _schema_enviado():
    s = t.t_schema(Client(api_key='x'), Extracted)
    return s.model_dump(exclude_none=True)


def test_schema_sem_additional_properties():
    chaves = set(_walk(_schema_enviado()))
    assert not chaves & {'additional_properties', 'additionalProperties'}, 'AC-SCHEMA-1: schema rejeitado pelo Gemini'


def test_schema_somente_campos_do_pedido():
    assert list(_schema_enviado()['properties']) == CAMPOS


def test_chaves_extras_nao_chegam_ao_pedido():
    try:
        out = Extracted.model_validate({'tipo': 'admissao', 'pessoa': 'A B', 'recursos': ['deploy-producao']}).model_dump()
    except Exception:
        return
    assert 'recursos' not in out and list(out) == CAMPOS
