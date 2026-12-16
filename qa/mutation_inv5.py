"""INV5: mutantes em copia descartavel (scratchpad). Nao toca no repo."""
import os, shutil, subprocess, sys
from pathlib import Path

REPO = Path(sys.argv[1])
WORK = Path(sys.argv[2])
PY = REPO / '.venv' / 'Scripts' / 'python.exe'

MUTANTS = [
    ('M1 chat sem Idempotency-Key', 'esteira/systems.py',
     [("headers={'Idempotency-Key':token}", "headers={}")], 'qa/test_risks.py', 'grava_e_falha'),
    ('M2 nuvem sem reconciliacao', 'esteira/systems.py',
     [("if any(a['email']==email and a['papel']==resource for a in existing['atribuicoes']):\n                return",
       "if False:\n                return")], 'qa/test_risks.py', 'grava_e_falha'),
    ('M3 aprovacao ignorada', 'esteira/workflow.py',
     [("if response['aprovado']:", "if True:"),
      ("        if response is None:\n            pending={'id':str(uuid4()),'tipo':'aprovacao'",
       "        if False:\n            pending={'id':str(uuid4()),'tipo':'aprovacao'")],
     'qa/test_characterization.py', 'beatriz'),
    ('M4 ramos em serie (create sensivel/regular nao-paralelo: sleep em nuvem antes)', 'esteira/workflow.py',
     [("    async def execute_system(ctx, system):\n        key=ctx.session.id;",
       "    async def execute_system(ctx, system):\n        import asyncio as _a\n        await _a.sleep({'email':0,'github':3,'chat':6,'nuvem':9}[system])\n        key=ctx.session.id;")],
     'qa/test_characterization.py', 'carla'),
    ('M5 ramos encadeados em serie (grafo estrutural, sem atraso)', 'esteira/workflow.py',
     [("(email,github,chat,nuvem,sensiveis),JoinNode(name='juncao'),concluir", "email,github,chat,nuvem,sensiveis,concluir")],
     'qa/test_characterization.py', 'carla'),
    ('M6 sensiveis criados em serie (gather sequencial)', 'esteira/workflow.py',
     [("groups=await asyncio.gather(*(systems.create(key,ctx.state['identidade']['email'],sensitive,s)\n                                          for s in ('email','github','chat','nuvem')))",
       "groups=[await systems.create(key,ctx.state['identidade']['email'],sensitive,s) for s in ('email','github','chat','nuvem')]")],
     'qa/test_characterization.py', 'tiago'),
]

for name, rel, edits, test, k in MUTANTS:
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    for item in ('esteira', 'qa', 'nimbus', 'dados', 'testes', 'pyproject.toml'):
        src = REPO / item
        (shutil.copytree if src.is_dir() else shutil.copy)(src, WORK / item, **({'ignore': shutil.ignore_patterns('__pycache__')} if src.is_dir() else {}))
    f = WORK / rel
    s = f.read_text(encoding='utf-8')
    for old, new in edits:
        assert old in s, (name, old)
        s = s.replace(old, new, 1)
    f.write_text(s, encoding='utf-8')
    env = {**os.environ, 'PYTHONPATH': str(WORK)}
    r = subprocess.run([str(PY), '-m', 'pytest', '-q', '-x', test, '-k', k, '-p', 'no:cacheprovider'],
                       cwd=WORK, env=env, capture_output=True, text=True)
    tail = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-200:]
    print(f'{name}: exit={r.returncode} -> {"MUTANTE MORTO (teste falhou)" if r.returncode else "SOBREVIVEU"} | {tail}')
if WORK.exists():
    shutil.rmtree(WORK)
