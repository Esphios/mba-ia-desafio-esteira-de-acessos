# FIX-W2A-BUDGET | orçamento finito de tempo por extração

Evidência: latência do Gemini observada de ~87 s a ~8 min por extração; `interpreter.py` não tem timeout por tentativa
(revisão independente de a7975c6). Camadas: genai 2.34.0 e ADK 2.2.0 não repetem (retry_options=None); só a aplicação repete (FIX-W2A-RETRY).

## Requisitos
- Interface: atributo `Interpreter.attempt_timeout` (segundos, por tentativa, padrão 300), lido a cada `extract`; pode ser alterado após a construção.
- AC-BUDGET-1: uma tentativa que excede `attempt_timeout` é cancelada e conta como tentativa transitória (repetida dentro do limite de 3 tentativas totais do FIX-W2A-RETRY); se uma tentativa seguinte responde, `extract` devolve a extração.
- AC-BUDGET-2: se todas as tentativas excedem o tempo, `extract` levanta `TimeoutError` após no máximo 3 tentativas; tempo total limitado a 3*attempt_timeout mais as esperas já definidas (5 s e 15 s).
Fora de escopo: prompt, schema, política, workflow, sistemas, número de tentativas.
