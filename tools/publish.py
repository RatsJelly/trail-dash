# Usage: python3 publish.py <staged web dir> <board> [<board> ...]
# Copies each board's .bin + manifest (ota entry stripped) into docs/, marks it available and live,
# and rewrites boards.json "version" from the published manifests. Run inside the repo root.
import json, sys, shutil, os, collections
src, boards = sys.argv[1], sys.argv[2:]
O = collections.OrderedDict
rd = lambda p: json.load(open(p, encoding='utf-8-sig'), object_pairs_hook=O)
wr = lambda p, d: json.dump(d, open(p, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
for b in boards:
    shutil.copyfile(f'{src}/firmware/{b}.bin', f'docs/firmware/{b}.bin')
    m = rd(f'{src}/manifest/{b}.json'); m.pop('ota', None); wr(f'docs/manifest/{b}.json', m)
bj, ex = rd('docs/boards.json'), rd('docs/board-extras.json')
# boards new since the page's list was made: take their entry from the build's tools/boards.json (next to web/)
tp = os.path.join(os.path.dirname(src.rstrip('/')), 'tools', 'boards.json')
if os.path.exists(tp):
    tl = rd(tp); tl = tl['boards'] if isinstance(tl, dict) else tl
    have = {x['id'] for x in bj['boards']}
    for t in tl:
        if t.get('id') in boards and t['id'] not in have:
            bj['boards'].append(O((k, t[k]) for k in ('id', 'family', 'name', 'model', 'chip', 'screen', 'status') if k in t))
for x in bj['boards']:
    if x['id'] in boards: x['available'] = True
for b in boards:
    if b not in ex['liveBoards']: ex['liveBoards'].append(b)
names = {x['id']: x['name'] for x in bj['boards']}
vers = O()
for b in ex['liveBoards']:
    p = f'docs/manifest/{b}.json'
    if os.path.exists(p): vers.setdefault(rd(p)['version'], []).append(b)
main = max(vers, key=lambda v: len(vers[v]))
others = [f'{v} for the ' + ' and '.join(names[b] for b in bs) for v, bs in vers.items() if v != main]
bj['version'] = main + (f' ({"; ".join(others)})' if others else '')
wr('docs/boards.json', bj); wr('docs/board-extras.json', ex)
print('version:', bj['version']); print('live:', ex['liveBoards'])
