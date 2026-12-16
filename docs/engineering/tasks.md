# Plano de execução (proposto)

| Unidade | Dependências | Ownership / saída | Gate |
|---|---|---|---|
| W0 baseline | nenhuma | coordenador: preflight, versões, conflitos globais Claude, aprovação, commit da metodologia | estático + baseline aprovada; sem implementar |
| W1 caracterização | W0 | coordenador/test author: `qa/` e harness de avaliação reproduzível; teste inicial contra candidato intacto | simuladores reais, contrato e testes congelados; registrar PASS/FAIL/BLOCKED por AC; não inventar RED |
| W2a interpretação e MCP | W1, falha comprovada | `esteira/interpreter.py`, `directory.py`; interface da validação em workflow sob ownership único | AC05-09, INV1/2; RED/GREEN para correções |
| W2b política e sistemas | W1, falha comprovada | `esteira/policy.py`, `systems.py` | AC10-11,17-23; INV1/3/5; RED/GREEN para correções |
| W2c workflow, persistência e API | W1, contratos W2a/b estáveis | `esteira/workflow.py`, `api.py`, `storage.py`; AC12-16,20,24-26 | ADK/MCP/HTTP reais, restart real; RED/GREEN para correções |
| W3 avaliação live | W1 + correções necessárias integradas | reviewer novo, SHA exato, execução completa dos 12 passos com Gemini habilitado | AC01-27, evidências externas, sem duplicação, regressão |
| W4 entrega | W3 PASS | coordenador: README, checagem de fork/branch, regressão no merge real | review independente, smoke clone limpo; publicar só com autorização |

W2a/b/c são unidades condicionais, não obrigação de modificar módulos. Se W1 comprovar atendimento, marque N/A para correções e avance. Para risco alto sem falha, acrescente teste justificado; não refatore por estilo. Ownership de `workflow.py` exclusivo; não despache dois implementadores que o alterem. Paralelismo de desenvolvimento no máximo dois e somente com contratos estáveis, worktrees/ambientes isolados. Execuções nos serviços padrão sempre serializadas; reset do simulador só em ambiente de teste autorizado. Se W3 falhar por comportamento, retorne à unidade específica com reprodução e RED antes da correção.

## Primeira sessão
1. Verificar `claude --version`, perfis em `/agents`, Python, uv e estado Git. Examinar CLAUDE.md globais e aninhados, sem ler segredos.
2. Rodar `python scripts/nimbus_preflight.py`; conferir adições propostas e conservar arquivos originais. Não sobrescrever instruções do usuário. Aprovação explícita da baseline; registrar SHA e commit separado das adições normativas.
3. `uv sync --locked` e `uv run pytest -q` para simuladores. Fixar ambiente antes de testes de produto. Validar somente fatos necessários sobre ADK 2.2.0 na documentação oficial/código instalado.
4. Criar `qa/` e manifesto dos testes conforme mapa aprovado, sem código funcional novo. Rodar caracterização inicial; confirmar falha comportamental para cada correção. Quando a baseline já passa, não fabricar RED.
5. Retomar unidades elegíveis conforme `state/project-state.json`. Qualquer alteração após revisão exige novo candidato. Não publicar sem autorização.
