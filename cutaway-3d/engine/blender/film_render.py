"""film_render.py - headless entry point.
blender -b --factory-startup -P film_render.py -- <scene.py> <words.json> <out_dir> [all | stills:1,90,300 | preview:0.35]

<scene.py> defines build(k, T) using cutaway_kit (imported as k) and the timing helper T (see Timing below) and returns
the film length in seconds. words.json is the whisper word list of the narration ([{w, s, e}], seconds)."""
import sys, os, json, re, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cutaway_kit as k


def norm(w):
    return re.sub(r"[^a-z0-9']", '', w.lower())


class Timing:
    """T('pit') -> start time of the first spoken 'pit'; T('pit', 2) -> second one; T.after('hose', 'pot') -> the first 'pot'
    after the first 'hose'; T.sent(i) -> (start, end) of sentence i; T.end -> end of the narration."""

    def __init__(self, words):
        self.W = [dict(w=norm(x['w']), raw=x['w'], s=x['s'], e=x['e']) for x in words]
        self.end = self.W[-1]['e'] if self.W else 30.0
        self.sents = []
        a = 0
        for i, x in enumerate(self.W):
            if x['raw'].strip().endswith(('.', '!', '?')) or i == len(self.W) - 1:
                self.sents.append((self.W[a]['s'], x['e'])); a = i + 1

    def __call__(self, word, n=1, after=0.0):
        word = norm(word); c = 0
        for x in self.W:
            if x['s'] + 1e-6 >= after and (x['w'] == word or (len(word) >= 4 and x['w'].startswith(word))):
                c += 1
                if c == n:
                    return x['s']
        raise KeyError(f'word not in narration: {word} #{n}')

    def after(self, w1, w2):
        return self(w2, after=self(w1))

    def end_of(self, word, n=1):
        t = self(word, n)
        for x in self.W:
            if abs(x['s'] - t) < 1e-6:
                return x['e']

    def sent(self, i):
        return self.sents[i]


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    scene_py, words_json, out_dir = argv[:3]
    mode = argv[3] if len(argv) > 3 else 'all'
    words = json.load(open(words_json, encoding='utf-8'))
    T = Timing(words)
    spec = importlib.util.spec_from_file_location('scene', scene_py); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    res_env = os.environ.get('CUTAWAY_RES', '1080x1920')
    res = tuple(int(x) for x in res_env.lower().split('x'))
    samp = int(os.environ.get('CUTAWAY_SAMPLES', '16' if mode == 'all' else '8'))
    k.reset_scene(res=res, samples=samp)
    length = mod.build(k, T)
    k.smooth_all()
    if hasattr(mod, 'CAM'):
        mod.CAM.finish()
    print('FILM_LENGTH', length, 'FRAMES', k.F(length))
    os.makedirs(out_dir, exist_ok=True)
    json.dump(dict(length=length, sfx=k.SFX), open(os.path.join(out_dir, 'sfx.json'), 'w'), indent=0)
    if mode.startswith('stills:'):
        frames = [int(x) for x in mode[7:].split(',')]
        k.bpy.context.scene.render.resolution_percentage = 50
        k.render(out_dir, length, frames=frames)
    elif mode.startswith('times:'):
        frames = [k.F(float(x)) for x in mode[6:].split(',')]
        k.bpy.context.scene.render.resolution_percentage = 50
        k.render(out_dir, length, frames=frames)
    elif mode.startswith('preview:'):
        k.render(out_dir, length, preview_scale=float(mode[8:]))
    else:
        k.render(out_dir, length)
    if '--save' in argv:
        k.bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out_dir, 'scene.blend'))
    print('DONE')


main()
