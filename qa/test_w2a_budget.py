"""Teste congelado FIX-W2A-BUDGET. Modelo falso que pendura; nenhuma chamada Gemini."""
import asyncio, json, time
import pytest
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.genai import types
from esteira.interpreter import Interpreter

OK = {'tipo': 'desligamento', 'pessoa': 'Priscila Alencar', 'time': None, 'cargo': None, 'nivel': None}


class HangLlm(BaseLlm):
    model: str = 'hang'
    penduradas: int = 99
    chamadas: int = 0

    async def generate_content_async(self, llm_request, stream=False):
        i = self.chamadas
        object.__setattr__(self, 'chamadas', i + 1)
        if i < self.penduradas:
            await asyncio.Event().wait()
        yield LlmResponse(content=types.Content(role='model', parts=[types.Part(text=json.dumps(OK))]))


@pytest.fixture(autouse=True)
def sem_espera(monkeypatch):
    real = asyncio.sleep
    async def curto(t, *a, **k): return await real(0)
    monkeypatch.setattr(asyncio, 'sleep', curto)


def run(llm, limite_externo=6):
    """Roda extract com attempt_timeout curto; um limite externo evita pendurar o teste."""
    async def go():
        it = Interpreter(model=llm)
        it.attempt_timeout = 0.3
        return await asyncio.wait_for(it.extract('Desligamento da Priscila Alencar.'), limite_externo)
    return asyncio.run(go())


def test_tentativa_pendurada_e_repetida():
    llm = HangLlm(penduradas=1)
    try:
        out = run(llm)
    except TimeoutError:
        pytest.fail('AC-BUDGET-1: tentativa pendurada nao foi repetida')
    assert out == OK and llm.chamadas == 2


def test_orcamento_total_finito():
    llm = HangLlm()
    t = time.time()
    with pytest.raises(TimeoutError):
        run(llm)
    assert time.time() - t < 4 and 1 <= llm.chamadas <= 3, 'AC-BUDGET-2: orcamento nao respeitado'
