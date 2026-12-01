"""topics.py - mass-produce 3D cutaway hideout scripts from grammar.json (turn chain, every fix names a part).

python topics.py generate --n 12 --seed 1124 --out samples.md     readable scripts + part cues
python topics.py mass --n 300 --seed 1 --out mass.jsonl           every consistent (shelter, threat, need, escalation, cliff) combo, shuffled
python topics.py list                                             counts

Each outline: script (one sentence per beat), parts [[cue word, part id]] (the word the part lands on in Blender), kit (the
template/structures.py builder that hosts it), cast, words and an estimated length at 4 words/s (standard 3.8 words/s pace)."""
import argparse, json, random, re, itertools
from pathlib import Path
HERE = Path(__file__).resolve().parent
WPS = 3.8


class Grammar:
    def __init__(self, path=HERE / 'grammar.json'):
        self.g = json.loads(Path(path).read_text(encoding='utf-8'))

    def combos(self):
        g = self.g
        for sh in g['shelters']:
            for th in g['threats']:
                brs = [b for b in sh['breaks'] if set(b['needs']) & set(th['tags'])]
                if not brs:
                    continue
                needs = [n for n in g['needs'] if set(n['for']) & set(sh['tags'])]
                escs = [e for e in g['escalations'] if set(e['needs']) & set(th['tags'])]
                cl = [c for tag in th['tags'] for c in g['cliffs'].get(tag, [])]
                for br, nd, es, c in itertools.product(brs, needs, escs, cl):
                    yield sh, th, br, nd, es, c

    def render(self, rng, sh, th, br, nd, es, cliff):
        g = self.g; T = g['templates']
        def fill(s):
            s = s.replace('{shelter.short}', g['short'].get(sh['id'], sh['id']))
            for k_, v in (('shelter.enter', sh['enter']), ('shelter.name', sh['name']), ('shelter.safe', sh['safe']), ('threat.np', th['np']),
                          ('threat.the', th['the']), ('threat.pron', th['pron']), ('threat.proof', th['proof']), ('threat.plural_the', th['plural_the']),
                          ('threat.plural', th['plural']), ('break', br['break']), ('fix', br['fix']), ('need.problem', nd['problem']),
                          ('need.fix', nd['fix']), ('esc.problem', es['problem']), ('esc.fix', es['fix']), ('cliff', cliff.replace('{shelter.short}', g['short'].get(sh['id'], sh['id'])))):
                s = s.replace('{' + k_ + '}', v)
            return s
        lines = [fill(sh['proof'] if (b == 'PROOF' and 'proof' in sh) else rng.choice(T[b])) for b in g['chain']]
        lines = [l[0].upper() + l[1:] for l in lines]
        script = ' '.join(lines)
        parts = br['parts'] + nd['parts'] + es['parts']
        n = len(script.split())
        title = f"how a {g['short'].get(sh['id'], sh['id'])} becomes a secret hideout"
        return dict(id=f"{sh['id']}-{th['id']}-{nd['id']}-{es['id']}", kit=sh['kit'], cast=th['cast'], title=title, script=script,
                    beats=lines, parts=parts, words=n, est_s=round(n / WPS + 1.4, 1),
                    caption=f"{title}\n#3danimation #hideout #survival")


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest='cmd')
    a1 = sub.add_parser('generate'); a1.add_argument('--n', type=int, default=10); a1.add_argument('--seed', type=int, default=1124); a1.add_argument('--out', default=None)
    a2 = sub.add_parser('mass'); a2.add_argument('--n', type=int, default=300); a2.add_argument('--seed', type=int, default=1); a2.add_argument('--out', default='mass.jsonl')
    sub.add_parser('list')
    a = ap.parse_args(); G = Grammar()
    C = list(G.combos())
    if a.cmd == 'list':
        print('shelters', len(G.g['shelters']), 'threats', len(G.g['threats']), 'needs', len(G.g['needs']), 'escalations', len(G.g['escalations']), 'consistent combos', len(C)); return
    rng = random.Random(a.seed); rng.shuffle(C)
    seen = set(); out = []
    for c in C:
        o = G.render(rng, *c)
        key = (c[0]['id'], c[1]['id'])
        if a.cmd == 'generate' and key in seen:
            continue
        seen.add(key); out.append(o)
        if len(out) >= a.n:
            break
    if a.cmd == 'mass':
        Path(a.out).write_text('\n'.join(json.dumps(o) for o in out), encoding='utf-8'); print('wrote', len(out), a.out); return
    md = []
    for o in out:
        md.append(f"## {o['id']}  ({o['words']} words, ~{o['est_s']} s, kit {o['kit']}, cast {o['cast']})\n\n{o['script']}\n\nparts: " + ', '.join(f'{w} -> {p}' for w, p in o['parts']) + '\n')
    txt = '\n'.join(md)
    if a.out: Path(a.out).write_text(txt, encoding='utf-8')
    print(txt)


if __name__ == '__main__':
    main()
