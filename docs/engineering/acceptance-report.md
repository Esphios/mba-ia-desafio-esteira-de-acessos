# Relatório de aceite (candidato)

Candidato de código validado live: `esteira/` em `9795a3e` (sem mudança posterior em `esteira/`); harness live `1120454`. Modelo usado: `gemini-3.5-flash-lite` (AI Studio). Evidências brutas ficam fora do Git (`nimbus-evidence-*`, pastas irmãs do repositório).

## Resultado live (um roteiro integral, 148 s, exit 0)
`python qa/live_flow.py` em checkout limpo: 32 verificações, 0 falhas. Extrações Gemini observadas: 9 (tempo por extração 1,8 a 9,3 s; as de ~7-9 s incluem 1 retentativa de 503 com espera de 5 s; 2 respostas 503 no log da API, nenhum 429). Não é possível observar o consumo exato de cota do AI Studio; contagem é por trilha e log.

## Rastreabilidade AC -> evidência
| AC | Determinístico (`qa/`) | Live (`qa/live_flow.py`) |
|---|---|---|
| 01 | test_static::test_ac01_* | sync em checkout limpo (`uv sync --locked`) |
| 02 | test_static::test_ac02_smoke_* | API real `esteira-api` :8000 |
| 03,04 | test_static::test_ac03_*, test_ac04_* | — |
| 05,10,20 | test_characterization::test_ac05_* | passo 2 |
| 06,07 | test_ac06_ac07_* | passos 3-4 |
| 08 | test_risks::test_ac08_* | passo 11 (log MCP) |
| 09,11 | test_static::test_ac09_ac11_* | — |
| 12,13,14 | test_ac12_ac13_ac14_* | passos 5-6 |
| 15,16,24,25 | test_ac15_ac16_ac24_ac25_* | passos 7, 11 |
| 17,18,19 | test_ac17_ac18_ac19_ac24_* | passo 8 |
| 21,22,23 | test_ac21_ac22_ac23_* | passos 9-10 |
| 26 | test_ac26_* + contrato nos demais | passos 2-11 |
| 27 | test_static::test_ac27_* | inspeção do README |
INV1-INV4: `qa/test_risks.py`. INV5: `qa/mutation_inv5.py` (M1-M6 mortos).

## Correções comportamentais (todas com RED/GREEN congelados)
FIX-W2A-SCHEMA, FIX-W2A-RETRY, FIX-W2A-BUDGET, FIX-W2A-TIMEOUT-CFG (specs em `docs/engineering/specs/`). Não houve defeito em política, workflow, sistemas ou API.

## Limites e pendências
- O live passou uma vez; a execução anterior (modelo `gemini-3.8-flash`, cota gratuita de 20/dia) falhou por 503/429 do provedor e por pendências NÃO reproduzidas (verificadores da Renata/Priscila, reinício da API no passo 11) cuja causa ficou indeterminada e não foi atribuída ao provedor.
- Retentativas dos sistemas: 8 tentativas, espera até 2 s; indisponibilidade ilimitada não é coberta.
- `verify` do gate vale no SHA do GREEN e com checkout LF.
