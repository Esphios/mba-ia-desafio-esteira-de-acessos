# Matriz de critérios de aceite

Fonte: `docs/desafio/enunciado.md`, seções Critérios de aceite e Fluxo do avaliador. Status inicial de todos os critérios: NÃO VALIDADO, salvo evidência estática parcial indicada. Todos devem ser demonstrados no candidato final, não apenas inferidos do código. AC identifica cada caixa do enunciado.

| AC | Critério observável | Passo avaliador | Evidência / teste planejado |
|---|---|---|---|
| AC01 | uv sync funciona; ADK fixado em série 2 >=2.2.0 | 1,12 | clone limpo, sync e versão instalada; pin estático observado |
| AC02 | README sobe API :8000 e serviços padrão | 1 | comandos reais e smoke HTTP |
| AC03 | dados/nimbus/testes intactos | 12 | git diff com base, arquivos não rastreados; diff de commits local retornou 0 |
| AC04 | sem chaves versionadas; .env ignorado, example sem segredo | 12 | git ls-files/check-ignore, auditoria de segredo no histórico e diff |
| AC05 | Carla: pedido completo, estruturado e concluído | 2 | POST real Gemini, contrato e verificador |
| AC06 | Rodrigo sem time: espera e zero acessos | 3 | GET estado/admin registro antes de responder |
| AC07 | Jurídico inválido: nova pergunta, zero acessos; Dados conclui | 4 | respostas via API, id novo, verificador |
| AC08 | consultas registradas no log MCP | 11 | log real com chamadas correspondentes |
| AC09 | diretório somente via MCP | 12 | inspeção/imports e integração MCP real |
| AC10 | verificador admissão exit 0 | 2,4,7,8 | Carla/Rodrigo/Tiago/Renata, código real do verificador |
| AC11 | política calculada em código, sem importar nimbus | 12 | união/deduplicação, testes de perfis, AST e revisão |
| AC12 | Beatriz: regulares presentes, sensíveis ausentes durante espera | 5 | estado real: sem infraestrutura e deploy-producao |
| AC13 | pendência identifica Sofia Arantes | 5 | JSON da pendência e MCP |
| AC14 | recusa conclui sem sensíveis | 6 | verificador --sem-sensiveis exit 0 |
| AC15 | Tiago: pendência persiste após reinício, aprovação cria sensíveis | 7 | parar processo API, iniciar com mesmos bancos, GET, POST, verificador |
| AC16 | repetir mesma resposta retorna 409 sem alteração | 7 | comparar estado e escritas antes/depois |
| AC17 | Renata conclui com chat 503 x3 e nuvem grava+504 x1 | 8 | configurar admin/falhas e executar pedido |
| AC18 | contagem por canal/papel =1 | 8 | estado consolidado e verificador |
| AC19 | nenhum efeito duplicado em todo registro | 8 | inspecionar GET /admin/registro desde reset |
| AC20 | quatro sistemas com intervalos sobrepostos | 2 | cruzar início/fim de escritas de sistemas diferentes |
| AC21 | Marcos sem acesso | 9 | verificador --desligado exit 0 |
| AC22 | Priscila intacta durante desligamento de Marcos | 9 | comparar estado antes/depois |
| AC23 | Priscila desligada apesar de email 503 x2 | 10 | configuração de falha e verificador --desligado |
| AC24 | trilha com extração, decisão, cada chamada/resultado | 11 | comparar trilha do Tiago com registro, incluindo tentativas |
| AC25 | trilha sobrevive reinício | 7,11 | comparar prefixo e registros novos pós-reinício |
| AC26 | contrato de todas as rotas, campos, formatos e status | 2-11 | assert cinco campos, estados, pendências, 404/409, trilha ordenada |
| AC27 | README Arquitetura/Garantias/Como rodar com referências existentes | 12 | inspeção e execução de comandos em clone limpo |

## Cenários extras internos, motivados por risco (não novos critérios oficiais)
- INV1: pedido malicioso ou ambíguo não acrescenta acesso; perfil inválido não produz escrita. Model output schema não contém recursos. Verificar via estado e registro reais.
- INV2: variar acentos, gênero e redação, omitir cada campo e enviar valor inválido; perguntar sem adivinhar. Modelo real no teste linguístico, fixture apenas para isolamento do workflow.
- INV3: testar grava_e_falha nos adaptadores restantes e em remoções; testar lento dentro do contrato, chave de chat estável, reconciliação de nuvem. Sem efeitos duplicados e sem tocar terceiros.
- INV4: resposta de aprovação inválida, pendência errada, id inexistente. Nenhum efeito indevido; 409/404 conforme contrato. Não impor formato extra além do contrato.
- INV5: mutação em checkout descartável removendo aprovação, chave de idempotência ou reconciliação, ou serializando ramos: pelo menos teste correspondente deve falhar. Não mutar pastas protegidas.
