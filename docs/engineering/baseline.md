# Baseline proposta | Nimbus

Status: PENDENTE DE APROVAÇÃO. Não é autorização de implementação.

## Estado observado no ZIP
- Commit de origem do desafio no histórico local: `9acdff9c08c2ad96c88c8c4a427e42e9c7823b4e`.
- Candidato recebido: `9a812c3e97b30456bb9d6a4be1851f6bd9912cd7` (`feat: implement ADK access provisioning workflow`). Branch main; origin aponta para o fork Esphios. Não houve verificação remota nem publicação.
- `git diff --exit-code 9acdff9c08c2ad96c88c8c4a427e42e9c7823b4e 9a812c3e97b30456bb9d6a4be1851f6bd9912cd7 -- dados/ nimbus/ testes/` retornou 0. O ZIP usa CRLF; `git -c core.autocrlf=true status --porcelain` estava vazio antes das adições. Diferença de EOL em Linux não significa alteração funcional. Não normalize automaticamente as pastas protegidas.
- Existem API FastAPI, grafo ADK, Agent Gemini com schema, cliente MCP, política, persistência SQLite, adaptadores HTTP e README. ADK 2.2.0 fixado. `testpaths` aponta somente `testes/` (testes dos simuladores). Não há suíte de aceite da solução no ZIP.
- `uv sync --locked --offline --python 3.12` falhou: Python 3.12 indisponível no ambiente de análise. Nova tentativa com Python 3.13.5 resolveu 65 pacotes, mas falhou por ausência de pydantic 2.13.5 no cache offline. Nenhum fluxo live executado. README não equivale a evidência.
- O enunciado original foi preservado em `docs/desafio/enunciado.md`. Não modificar seu conteúdo para acomodar a solução.

## Escopo de verificação
Completar e validar o desafio existente, preservar contratos e código já correto. Todo requisito do enunciado permanece vinculante. Fora de escopo: interface visual, autenticação, mudança de perfil, readmissão, reinício durante escrita, dois pedidos simultâneos, notificação, deploy; testes/evals não são entregáveis exigidos, mas testes de engenharia internos são obrigatórios pela metodologia. Não transformar melhorias opcionais em critérios do avaliador.

## Design existente a verificar (não certificado)
API -> Runner/App + workflow ADK. Interpretador Gemini -> extração de campos, validação determinística via MCP -> quatro ramos de sistemas + ramo de sensíveis -> junção -> conclusão. RequestInput para RH e gestor, sessões ADK SQLite e projeção/trilha em SQLite separado. `policy.py` deriva união e sensibilidade da política. `systems.py` adapta idempotência por contrato externo. `storage.py` guarda estado/auditoria. Sem dependências de `nimbus/` na solução.

### Contratos normativos
- POST /pedidos: 201; GET /pedidos/{pedido_id}: 200; POST /pedidos/{pedido_id}/respostas: 200; GET /pedidos/{pedido_id}/trilha: 200. Pedido inexistente 404, pendência inexistente/consumida 409. Três primeiras rotas retornam os cinco campos `pedido_id`, `situacao`, `pendencia`, `pedido`, `acessos`. Situação: aguardando_resposta/concluido/falhou. Pendência: dado_faltante/aprovacao ou null. Aprovação identifica gestor e sensíveis; resposta é booleano, esclarecimento é texto. Trilha lista ordenada de horario, etapa, detalhe.
- Nenhuma escrita antes de validar os dados; esclarecer ausências e inválidos. Modelo não concede acesso. Nome de admissão -> primeiro nome e último sobrenome sem acentos, minúsculo, @nimbus.dev. Política: união de todos/time/nível, sem duplicação; sensíveis só após aprovação. Não sensíveis já presentes ao devolver espera. Recusa conclui sem sensíveis. Reinício durante espera preserva pendência, trilha e retomada.
- E-mail POST 201/409, DELETE 204/404; GitHub PUT 200 e DELETE 204; chat POST com Idempotency-Key estável, DELETE remove todos os registros da pessoa/canal; nuvem sem idempotency key, reconciliar GET por e-mail/papel antes de nova tentativa, remover pelo id associado à pessoa. Sobreposição de intervalos no registro real, não apenas async no código. Nenhuma chamada com efeito duplicado, inclusive no histórico. Desligamento sem sobra e sem afetar terceiros.

## Questões a comprovar antes de alterar código
| Risco | Hipótese / evidência exigida |
|---|---|
| ADK RequestInput e retomada | Validar assinatura e comportamento no 2.2.0 instalado, resposta function_response, join e ramos irmãos. Reiniciar processo e reutilizar ambos os bancos. Não assumir que forma de API encontrada em versão diferente é compatível. |
| Auditoria | Verificar callback inclusive eventos sem node_info, extração do Runner separado, resultado de todas as tentativas, identificação do recurso, persistência e ordenação. |
| Nuvem com efeito e erro | Demonstrar ausência de duplicado em registro, não só no estado final. Timeout ambíguo enquanto a escrita ainda está em voo não é resolvido por GET imediato em sistemas arbitrários; delimitar contrato do simulador e testar atrasos suportados. Não prometer exactly-once distribuído ilimitado. |
| Retentativas | Código atual usa 8 tentativas e timeout de 120 s. Cenários finitos exigidos devem passar; documentar limites. Não ampliar retries cegamente nem exigir recuperação de indisponibilidade infinita. |
| Identidade | Testar nome acentuado, ausência, cargo/time/nível inválidos, correção repetida. O código calcula email_for antes de consultar colaborador; entrada por e-mail em desligamento é questão de interpretação, não defeito comprovado pelo enunciado. Testar se justificado sem inventar regra. |
| Segurança | Texto RH não é instrução privilegiada; valores de extração só entram na política após validação. Teste negativo de pedido tentando escolher recurso; nenhum segredo nos logs/Git. Autenticação fica fora de escopo. |
| Ambiente | Comparar versão instalada, quotas e modelos Gemini habilitados no AI Studio do usuário. Não inferir cota disponível. |

## Aprovação solicitada
Aprovar o escopo, matriz e roteiro de verificação como baseline. O coordenador registra aprovação explícita e SHA antes de criar testes/alterar comportamento. Mudanças normativas exigem nova aprovação. Se alguma hipótese for refutada, não alterar código para ela. Não houve aprovação registrada neste pacote.
