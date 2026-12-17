"""Regenerate the three gate tables in PIPELINE.md section 5 from gates.json:  python lib/gatedocs.py"""
import json, os, re
PIPE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = json.load(open(os.path.join(PIPE, 'gates.json')))['gates']
def lim(g):
    v = g['value']; return f"between {v[0]}..{v[1]}" if g['op'] == 'between' else f"{g['op']} {v}"
def table(tier):
    rows = ['| id | metric | limit | sev | meaning |', '|---|---|---|---|---|']
    for g in G:
        if g['tier'] == tier:
            sev = g['severity'] + (' (known open)' if g.get('known_open') else '')
            rows.append(f"| `{g['id']}` | `{g['metric']}` | {lim(g)} | {sev} | {g['desc']} |")
    return '\n'.join(rows)
p = os.path.join(PIPE, 'PIPELINE.md'); s = open(p).read()
for tier, name, nxt in (('fast', 'FAST', 'MEDIUM'), ('medium', 'MEDIUM', 'HEAVY'), ('heavy', 'HEAVY', None)):
    pat = re.compile(r'(### %s\n)(\| id .*?\n)(?=\n)' % name, re.S)
    assert pat.search(s), name
    s = pat.sub(lambda m: m.group(1) + table(tier) + '\n', s, count=1)
open(p, 'w').write(s); print('gate tables regenerated')
