# FIX-W2A-RETRY | retentativa limitada para falha transitória do Gemini

Evidência (live, W3, SHA c56670d): `503 UNAVAILABLE "This model is currently experiencing high demand ... usually temporary"`
em `Interpreter.extract` tornou o pedido `falhou` sem nova tentativa. Retentativa existe nos sistemas, não no modelo.
Decisão técnica dentro da baseline (robustez de execução; sem mudar contrato HTTP, política ou ADK).

## Requisitos
- AC-RETRY-1: erro transitório do modelo (`google.genai.errors.ServerError`, 5xx) é repetido com espera crescente, no máximo 3 tentativas no total; se uma tentativa tiver sucesso, `extract` devolve a extração normal.
- AC-RETRY-2: falha persistente propaga o erro original após no máximo 3 tentativas (sem laço ilimitado).
- AC-RETRY-3: 429 de cota diária esgotada (mensagem contendo `PerDay` ou `per day`) e demais erros 4xx (ex.: 400) NÃO são repetidos (1 tentativa). 429 temporário (por minuto) pode ser repetido dentro do limite de 3.
Fora de escopo: prompt, schema, política, workflow, sistemas.
