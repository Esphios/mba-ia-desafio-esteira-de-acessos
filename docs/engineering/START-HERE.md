# Iniciar no Claude Code

Este pacote é uma adaptação específica do repositório, não uma exportação integral do plugin genérico. Contém os cinco perfis locais, política, gate/runner do kit e documentos do projeto. O ZIP preserva `.git`, o código e o README original. As adições estão sem commit, para revisão e aprovação. Não carregue os mesmos perfis de outro plugin simultaneamente. Nenhuma alteração de permissões/settings foi feita.

Extraia em um diretório novo, sem sobrescrever sua cópia atual. No PowerShell:

```powershell
$Repo = (Resolve-Path (Read-Host 'Raiz extraída do repositório esteira-de-acessos')).Path
Set-Location -LiteralPath $Repo
git status --short
claude --version
python --version
uv --version
python scripts/nimbus_preflight.py
claude --model sonnet --effort medium
```

Use `/agents` para conferir os perfis disponíveis. Confirme suporte a aliases e effort/maxTurns na versão instalada. Se o CLI não reconhecer --effort, confira `claude --help` e ajuste sem ocultar o fallback. O usuário deve aprovar baseline, não cada operação rotineira dentro do escopo aprovado.

## Prompt inicial

Leia CLAUDE.md, state/project-state.json, docs/engineering/baseline.md, requirements-matrix.md e tasks.md. Preserve a implementação existente e os arquivos protegidos. Atue como coordenador técnico em W0, revise os achados estáticos e conflitos de instruções, rode o preflight e confira a disponibilidade do ambiente. Não faça implementação funcional nem escreva testes de aceite antes da aprovação explícita da baseline. Mostre somente decisões impeditivas, riscos concretos, evidências e a aprovação necessária. Após aprovação registrada, prossiga pelas unidades elegíveis até entrega ou bloqueio global genuíno. Use os perfis locais, scripts antes de agentes, revisão independente e test-first de correções; não invente RED para código já existente. Use Gemini real apenas onde necessário e confirme cotas. Registre bloqueios locais e avance unidades independentes. Não faça push ou deploy sem autorização.

## Retomada

Execute a próxima unidade elegível conforme CLAUDE.md, estado e contratos. Não reabra baseline aprovada sem motivo. Preserve evidências e SHA. Continue até entrega ou bloqueio global genuíno, sem polling ou retries cegos. Não invente resultados, consumo ou independência da avaliação.
