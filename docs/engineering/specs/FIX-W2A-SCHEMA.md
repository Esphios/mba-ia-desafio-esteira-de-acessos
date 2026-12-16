# FIX-W2A-SCHEMA | schema de saída do interpretador aceito pelo Gemini

Evidência (live, 1 requisição, modelo do `.env`, ADK 2.2.0): `Interpreter.extract` falha com
`400 INVALID_ARGUMENT ... Unknown name "additional_properties" at 'generation_config.response_schema'`.
Causa: `Extracted` usa `extra='forbid'`; o schema enviado ao Gemini contém `additional_properties: False`.

## Requisito (AC05-AC07, AC26; req. 1 do enunciado)
- AC-SCHEMA-1: o schema que o ADK/genai envia ao Gemini para `Extracted` (após `google.genai._transformers.t_schema`) não contém `additional_properties` (nem `additionalProperties`) em nenhum nível.
- AC-SCHEMA-2: o schema continua com exatamente os campos `tipo, pessoa, time, cargo, nivel` (o modelo não recebe campo para escolher acessos).
- AC-SCHEMA-3: saída do modelo com chaves extras (ex.: `recursos`) nunca chega ao pedido estruturado nem à política: `Extracted.model_validate(...).model_dump()` não contém a chave extra (rejeitar com erro ou descartar são ambos aceitos).
Fora de escopo: prompt, modelo, política, workflow, contrato HTTP.
