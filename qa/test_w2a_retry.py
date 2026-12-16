"""Teste congelado FIX-W2A-RETRY. Modelo falso (BaseLlm); nenhuma chamada Gemini."""
import asyncio, json
import pytest
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.genai import errors, types
from esteira.interpreter import Interpreter

OK = {'tipo': 'desligamento', 'pessoa': 'Priscila Alencar', 'time': None, 'cargo': None, 'nivel': None}


class FlakyLlm(BaseLlm):
    model: str = 'flaky'
    erros: list = []
    chamadas: int = 0

    async def generate_content_async(self, llm_request, stream=False):
        i = self.chamadas
        object.__setattr__(self, 'chamadas', i + 1)
        if i < len(self.erros):
            raise self.erros[i]
        yield LlmResponse(content=types.Content(role='model', parts=[types.Part(text=json.dumps(OK))]))


def e5xx(): return errors.ServerError(503, {'error': {'code': 503, 'message': 'high demand', 'status': 'UNAVAILABLE'}})
def e429(msg): return errors.ClientError(429, {'error': {'code': 429, 'message': msg, 'status': 'RESOURCE_EXHAUSTED'}})
def e400(): return errors.ClientError(400, {'error': {'code': 400, 'message': 'bad', 'status': 'INVALID_ARGUMENT'}})


@pytest.fixture(autouse=True)
def sem_espera(monkeypatch):
    async def nada(*a, **k): return None
    monkeypatch.setattr(asyncio, 'sleep', nada)


def run(llm):
    return asyncio.run(Interpreter(model=llm).extract('Desligamento da Priscila Alencar.'))


def test_transitorio_recupera():
    llm = FlakyLlm(erros=[e5xx(), e5xx()])
    assert run(llm) == OK, 'AC-RETRY-1: 503 transitório não foi repetido'
    assert llm.chamadas == 3


def test_persistente_limitado():
    llm = FlakyLlm(erros=[e5xx()] * 10)
    with pytest.raises(errors.ServerError):
        run(llm)
    assert 1 <= llm.chamadas <= 3


def test_cota_diaria_nao_repete():
    llm = FlakyLlm(erros=[e429('Quota exceeded for metric ... GenerateRequestsPerDayPerProjectPerModel ... PerDay')] * 5)
    with pytest.raises(errors.ClientError):
        run(llm)
    assert llm.chamadas == 1


def test_4xx_nao_repete():
    llm = FlakyLlm(erros=[e400()] * 5)
    with pytest.raises(errors.ClientError):
        run(llm)
    assert llm.chamadas == 1
