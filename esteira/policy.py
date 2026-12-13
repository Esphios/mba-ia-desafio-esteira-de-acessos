"""All authorization decisions live here, independent of model output."""
import json
import re
import unicodedata
from pathlib import Path

POLICY = Path(__file__).resolve().parents[1] / 'dados' / 'politica.json'
KEYS = {'email': 'email', 'times_github': 'github', 'canais': 'chat', 'papeis_nuvem': 'nuvem'}


def normalize(value):
    value = unicodedata.normalize('NFKD', value.strip().casefold())
    return ''.join(c for c in value if not unicodedata.combining(c))


def email_for(person):
    parts = normalize(person).split()
    if len(parts) < 2 or any(not re.fullmatch(r'[a-z]+', p) for p in parts):
        raise ValueError('Informe nome e sobrenome completos, somente letras')
    return f'{parts[0]}.{parts[-1]}@nimbus.dev'


def load_policy():
    return json.loads(POLICY.read_text(encoding='utf-8'))


def plan(team, level):
    policy = load_policy()
    blocks = [policy['todos'], policy['por_time'][team], policy['por_nivel'][level]]
    regular, sensitive = [], []
    for key, system in KEYS.items():
        resources = ['conta'] if key == 'email' and any(b.get(key) for b in blocks) else (
            [] if key == 'email' else sorted({r for b in blocks for r in b.get(key, [])}))
        for resource in resources:
            access = {'sistema': system, 'recurso': resource}
            (sensitive if resource in policy['sensiveis'].get(key, []) else regular).append(access)
    return regular, sensitive


def all_resources(system):
    key = {'github': 'times_github', 'chat': 'canais'}[system]
    p = load_policy()
    blocks = [p['todos'], *p['por_time'].values(), *p['por_nivel'].values(), p['sensiveis']]
    return sorted({r for b in blocks for r in b.get(key, [])})
