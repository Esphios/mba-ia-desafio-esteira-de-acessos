"""QA-only API launcher with a deterministic fake interpreter (never Gemini).
Usage: python qa/fake_api.py PORT"""
import re, sys, json, unicodedata
import uvicorn
from esteira.api import create_app


def _n(s):
    return ''.join(c for c in unicodedata.normalize('NFKD', s.casefold()) if not unicodedata.combining(c))


class FakeInterpreter:
    """Rule-based stand-in. Texto '@json {...}' devolve o JSON literal."""
    async def extract(self, text, previous=None, field=None):
        if text.startswith('@json '):
            data = json.loads(text[6:])
            ext = {k: data.get(k) for k in ('tipo', 'pessoa', 'time', 'cargo', 'nivel')}
        else:
            t = _n(text)
            ext = {'tipo': None, 'pessoa': None, 'time': None, 'cargo': None, 'nivel': None}
            if previous and field:
                ext = dict(previous)
                ans = re.sub(r'^(e|é)?\s*do\s+time\s+(de\s+)?', '', _n(text).strip(), flags=re.I)
                ext[field] = ans.strip(' .') or None
                return ext
            ext['tipo'] = 'desligamento' if 'desligamento' in t else ('admissao' if 'admissao' in t else None)
            m = re.search(r'(?:admiss[ãa]o|desligamento) d[aoe] ([^\W\d_]+ [^\W\d_]+)', text, re.I)
            if m: ext['pessoa'] = m.group(1).strip()
            for tm in ('pagamentos', 'risco', 'plataforma', 'dados'):
                if re.search(r'time (de |do )?' + tm, t): ext['time'] = tm
            if 'engenheir' in t and 'software' in t: ext['cargo'] = 'engenheiro-de-software'
            elif 'analista de produto' in t: ext['cargo'] = 'analista-de-produto'
            for lv, pat in (('junior', 'junior'), ('pleno', 'plen[oa]'), ('senior', 'senior')):
                if re.search(pat, t): ext['nivel'] = lv
        return ext


if __name__ == '__main__':
    uvicorn.run(create_app(interpreter=FakeInterpreter()), host='127.0.0.1', port=int(sys.argv[1]), log_level='warning')
