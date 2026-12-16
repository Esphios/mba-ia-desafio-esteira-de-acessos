# FIX-W2A-TIMEOUT-CFG | timeout por tentativa configurável, padrão 60 s

Evidência: modelo `gemini-3.5-flash-lite` respondeu a extração em ~3 s por chamada (sonda, 1 sucesso); o padrão de 300 s do
FIX-W2A-BUDGET dá teto de 3*300+20 = 920 s por extração e prende o `lock` da API. Com 60 s o teto é 3*60+20 = 200 s.
Modelos lentos (observado 87 s a 8 min com `gemini-3.8-flash`) exigem poder aumentar o valor por ambiente.

## Requisitos
- AC-CFG-1: sem configuração, `Interpreter().attempt_timeout == 60`.
- AC-CFG-2: a variável de ambiente `ESTEIRA_ATTEMPT_TIMEOUT` (segundos, número positivo) define `attempt_timeout` na construção; valor ausente, vazio, não numérico ou <= 0 cai no padrão 60.
- AC-CFG-3: atribuir `interpreter.attempt_timeout` após a construção continua válido (comportamento do FIX-W2A-BUDGET preservado).
Fora de escopo: número de tentativas, esperas, prompt, schema, contrato HTTP.
