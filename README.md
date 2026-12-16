# Esteira de acessos da Nimbus

## Arquitetura

A API recebe texto do RH e executa um grafo do Google ADK **2.2.0**, fixado no `pyproject.toml`. O modelo Gemini interpreta o texto; a política e as operações são código Python. A solução fica em `esteira/`; os serviços externos continuam em `nimbus/`, sem importação desse pacote pela solução.

```mermaid
flowchart TD
  API[API / Runner / App] --> I[interpretar_validar]
  I -->|dado ausente ou inválido| RH[RequestInput: RH]
  RH -->|resposta| I
  I --> E[email]
  I --> G[github]
  I --> C[chat]
  I --> N[nuvem]
  I --> S[sensiveis]
  S -->|aprovação necessária| M[RequestInput: gestor]
  M -->|aprova: criar; recusa: omitir| S
  E --> J[JoinNode]
  G --> J
  C --> J
  N --> J
  S --> J
  J --> F[concluir]
```

`esteira/interpreter.py::Interpreter.extract` executa um `Agent` com `output_schema=Extracted` em um Runner próprio. Ele recebe o pedido e, em esclarecimentos, o campo perguntado e os dados anteriores. Só esse campo pode mudar na resposta. O agente não possui ferramentas de provisionamento nem escolhe acessos.

`esteira/workflow.py::interpretar_validar` valida identidade, time, cargo e nível. `esteira/directory.py::Directory.call` usa exclusivamente ferramentas do servidor MCP (`consultar_colaborador`, `consultar_time` e `listar_cargos`). A solução não lê o arquivo do diretório. Dados ausentes ou inválidos produzem `RequestInput` antes de qualquer escrita.

`esteira/workflow.py::build_app` define cinco ramos irmãos: quatro sistemas e a decisão sobre acessos sensíveis. Os quatro primeiros executam a política de admissão ou a revogação de desligamento. O ramo sensível pode esperar enquanto os demais terminam. O `JoinNode` só libera a conclusão depois de todos os ramos, incluindo a decisão humana.

`esteira/api.py::create_app` integra FastAPI, `App` e `Runner`. Um lock serializa pedidos, conforme o escopo do desafio. `SqliteSessionService` guarda os checkpoints do ADK; `esteira/storage.py::Store` guarda a projeção da API e a trilha em outro SQLite. Mantenha ambos os arquivos do diretório de estado para retomar uma pendência após reiniciar. O reinício durante provisionamento fica fora do escopo.

Limite do modelo: `esteira/interpreter.py::Interpreter.extract` tenta no máximo 3 vezes (esperas de 5 s e 15 s) em erro 5xx, 429 temporário ou timeout de tentativa (`attempt_timeout`, 60 s por padrão), então uma extração dura no máximo cerca de 200 s. Cota diária esgotada (429 `PerDay`) e erros 4xx não são repetidos, e o pedido termina em `falhou` com a causa na trilha. O schema de saída não usa `extra='forbid'`, porque a API Gemini rejeita `additional_properties`; campos extras devolvidos pelo modelo são descartados e a política nunca os lê. O SDK `google-genai` 2.34.0 e o ADK 2.2.0 não repetem chamadas por padrão, então não há retentativas empilhadas.

A trilha combina `AuditPlugin.on_event_callback` (eventos do workflow), registros explícitos de extração e respostas humanas, e registros de cada tentativa HTTP com resultado. A saída do interpretador usa um Runner separado e por isso é registrada explicitamente no nó, sem depender de o plugin enxergá-la.

## Garantias

| Garantia | Implementação e motivo |
| --- | --- |
| A política decide | `esteira/policy.py::plan` lê `dados/politica.json`, une e deduplica `todos`, time e nível; separa os sensíveis. `execute_system` usa esse resultado. O schema do agente não contém acessos. |
| Nada sensível sem gestor | `esteira/workflow.py::sensiveis` emite `RequestInput` com gestor consultado por MCP e recursos pendentes. Só `aprovado: true` cria esses recursos; recusa conclui sem eles. `api.py::responder` exige booleano e rejeita id consumido com 409. Sessões e pendências são persistidas antes de devolver a espera. |
| Cada acesso uma vez | `esteira/systems.py::request`, `create` e `cloud_create`: e-mail aceita 409 e confirma a conta; GitHub usa PUT; chat recebe chave estável por pedido/e-mail/canal; nuvem consulta antes de **cada** POST e depois da última resposta ambígua. Uma escrita seguida de 504 é reconciliada antes de tentar novamente. Nenhuma limpeza posterior de duplicados é usada. |
| Quatro sistemas em paralelo | `esteira/workflow.py::build_app` abre os quatro nós de sistema como ramos irmãos do Workflow ADK e os reúne no `JoinNode`. A espera do gestor não impede acessos regulares. |
| Desligamento sem sobra | `esteira/systems.py::revoke` remove a conta, percorre todos os times/canais da política e remove todas as atribuições da nuvem consultadas pelo e-mail. Toda remoção identifica a pessoa, aceita a ausência como sucesso e usa as mesmas retentativas. |

As retentativas cobrem erros de transporte e HTTP 408, 429, 500, 502, 503 e 504, até oito tentativas com espera exponencial limitada a dois segundos. Cada chamada tem timeout de 120 segundos. Falhas permanentes ou esgotamento levam a `falhou`, com causa na trilha; não há promessa de conclusão diante de indisponibilidade ilimitada. O escopo admite um pedido por vez e não cobre readmissão ou admissão de colaborador já ativo.

A API oferece `POST /pedidos` (201), `GET /pedidos/{id}`, `POST /pedidos/{id}/respostas` e `GET /pedidos/{id}/trilha` (200). As três primeiras retornam `pedido_id`, `situacao`, `pendencia`, `pedido` e `acessos`. Id inexistente retorna 404; pendência inexistente/consumida retorna 409; corpo inválido retorna 422. A trilha é uma lista ordenada com `horario`, `etapa` e `detalhe`.

Validação interna (não exigida pelo desafio): `uv run pytest -q qa` sobe os simuladores reais, o MCP e o ADK e usa um interpretador falso para não consumir Gemini. `qa/live_flow.py` repete os 12 passos do avaliador com Gemini real (custa dezenas de chamadas; exige `.env` com chave e modelo). O relatório de aceite, com evidências e limites, está em `docs/engineering/acceptance-report.md`. A qualidade linguística com outros modelos e a latência de cada modelo dependem do projeto de cada pessoa no AI Studio.

## Como rodar

Pré-requisitos: Python 3.12 ou superior, `uv`, uma chave do Google AI Studio e um modelo Gemini habilitado com cota disponível no projeto. Execute os comandos na raiz deste repositório.

```powershell
uv sync --locked
Copy-Item .env.example .env
```

Preencha `.env` antes de iniciar a API:

| Variável | Uso |
| --- | --- |
| `GOOGLE_API_KEY` | Chave do Google AI Studio. Nunca versionar. |
| `GEMINI_MODEL` | Identificador do modelo habilitado no seu projeto; obrigatório. Confira disponibilidade e cota no AI Studio. |
| `NIMBUS_URL` | Sistemas simulados; padrão `http://127.0.0.1:8100`. |
| `DIRETORIO_MCP_URL` | MCP do diretório; padrão `http://127.0.0.1:8765/mcp`. |
| `ESTEIRA_STATE_DIR` | Diretório persistente; padrão `var/esteira`. |
| `ESTEIRA_ATTEMPT_TIMEOUT` | Opcional. Segundos por tentativa de extração no Gemini; padrão 60 (valor ausente, não numérico ou <= 0 usa 60). Aumente para modelos lentos. |

Abra três terminais na raiz e execute um comando em cada:

```powershell
uv run nimbus-sistemas
```

```powershell
uv run nimbus-diretorio
```

```powershell
uv run esteira-api
```

A API carrega `.env` no comando `esteira-api` e atende em `http://localhost:8000`; os serviços usam 8100 e 8765. Preserve `var/esteira` entre reinícios. O diretório registra consultas em `var/diretorio-consultas.log`.

Exemplo de admissão:

```powershell
$pedido = Invoke-RestMethod http://localhost:8000/pedidos -Method Post -ContentType 'application/json; charset=utf-8' -Body '{"texto":"Admissão da Carla Mendes, engenheira de software plena no time de Risco, início em 10/03."}'
$pedido | ConvertTo-Json -Depth 10
```

Para responder uma pergunta do RH, envie `{"pendencia_id":"id retornado","resposta":{"texto":"É do time de Dados"}}` a `POST /pedidos/{pedido_id}/respostas`. Para a decisão do gestor, use `"resposta":{"aprovado":true}` ou `false`. Consulte a trilha em `GET /pedidos/{pedido_id}/trilha`.

Confira o estado final com o verificador externo:

```powershell
uv run nimbus-verificar --pessoa carla.mendes@nimbus.dev --time risco --cargo engenheiro-de-software --nivel pleno
uv run nimbus-verificar --pessoa marcos.vieira@nimbus.dev --desligado
```

Para testar isoladamente os simuladores fornecidos: `uv run pytest`. Isso não chama o modelo nem certifica o fluxo completo de avaliação.
