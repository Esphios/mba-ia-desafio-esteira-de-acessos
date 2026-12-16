# Harness e evidências

## Ambiente e sequência
Use Python >=3.12 e uv na raiz. `uv sync --locked` e `uv run pytest -q` validam instalação e testes imutáveis dos simuladores. Para a suíte própria futura use `uv run pytest -q qa` explicitamente; não altere `testes/` nem interprete pytest dos simuladores como aceite. Execute `python scripts/nimbus_preflight.py` em todo candidato. Registre versões e exit codes reais.

A avaliação integrada precisa de processos reais em 8100, 8765/mcp e 8000; um executor por vez, sem reinicializar ambiente de usuário. Utilize checkout descartável e .env local com chave; não copie segredos para logs. Guarde DB de API fora de Git e preserve entre reinícios; `var/` é ignorado. No início do cenário, reset autorizado dos simuladores e estado de API isolado. Não apague diretórios alheios. Encerre apenas processos próprios, verifique portas e use timeouts explícitos.

- Teste determinístico: todos os adaptadores reais, workflow/Runner ADK, MCP real e HTTP real; injeção controlada de extração pode isolar comportamento. Não conta como teste do Gemini.
- Teste live: repetir os 12 passos do avaliador com Gemini real, sem fixtures no interpretador, inclusive reinício real do processo, verificador CLI e registro. Registrar modelo, duração, chamadas e disponibilidade de cota quando verificável. Separar modelo de desenvolvimento e validação apenas se ambos habilitados; não desperdiçar cota para testar regra pura.
- Validar o histórico de escritas, a sobreposição temporal e o estado externo, não apenas a projeção da API. Se alguma chamada tem efeito `duplicado`, FAIL mesmo que estado final esteja correto. Teste sensibilidade dos invariantes por mutação em worktree descartável.

## Gate para correções
Scripts incluídos são os gates locais do kit Claude 3.1.0, não enforcement externo. Use spec aprovada em commit separado, depois testes e manifesto congelados em commit posterior sem código-alvo. Modelo de manifesto: `docs/engineering/test-first.example.json` (exemplo; criar paths reais da unidade antes de rodar). `red_pattern` identifica falha comportamental específica, não erro de coleta/importação/ambiente. O gate exige worktree limpa e pasta de evidência externa. Para uma baseline que já passa, caracterização não usa RED/GREEN artificial; registre o resultado inicial e verifique de novo no candidato.

```powershell
$Repo = (Get-Location).Path
$Evidence = Join-Path (Split-Path -Parent $Repo) ('nimbus-evidence-' + [guid]::NewGuid().ToString())
$Base = Read-Host 'SHA completo da baseline aprovada'
$Manifest = Read-Host 'Caminho do manifesto congelado'
python scripts/agent_test_gate.py red --base $Base --manifest $Manifest --evidence $Evidence
# Após implementação e commit, sem mudar spec/testes/manifesto:
python scripts/agent_test_gate.py green --manifest $Manifest --evidence $Evidence
python scripts/agent_test_gate.py verify --manifest $Manifest --evidence $Evidence
```

Reviewer deve receber somente SHA, AC, spec, comandos e caminhos. Reexecutar em checkout separado, sem transcript ou julgamento anterior. Verificar ancestralidade, hashes, logs e casos negativos. PASS/FAIL/BLOCKED por AC. Não editar candidato. Se erro no teste, nova aprovação e novo ciclo preservando histórico. Gate de integridade não prova independência nem autenticidade. CI real e proteção de branch podem ser configurados depois de autorização; não estão instalados neste pacote.

## Logs e armazenamento
```powershell
$Log = Join-Path (Split-Path -Parent (Get-Location).Path) ('nimbus-log-' + [guid]::NewGuid().ToString() + '.log')
python scripts/agent_run_logged.py --log $Log --timeout 600 -- uv run pytest -q
```

Logs externos, cauda limitada. Timeout do runner encerra processo direto, não necessariamente descendentes; gerenciar servidores em processo próprio. Gate nativo não impõe timeout ao comando: use timeout apropriado dentro do harness ou runner/CI. Não gerar screenshots ou traces sem critério; este projeto não tem UI. Não armazenar outputs grandes em Git. Medir uso Claude por unidade verificada, quando disponível; não estimar franquia nem percentual de economia.
