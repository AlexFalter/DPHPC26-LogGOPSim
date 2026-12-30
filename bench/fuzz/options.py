"""The simulator's output options on random programs, compared with upstream: standard output and every file
written. See README.md for the one expected difference.

usage: options.py BUILD_DIR"""
import sys, os, random, subprocess, tempfile, re, glob, collections, multiprocessing as mp
W = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.argv = ['x', '0', '0', W]
from valid import program, ENV, BASE, clean
OPT = {'verbose': ['-v'], 'qstat': ['--qstat', 'q'], 'timeline': ['-V', 't.viz'], 'batch': ['-b'], 'progress': ['--progress']}
norm = lambda o: [re.sub(r'\b(node_index|offset): ', 'node: ', l) for l in clean(o)]
def one(seed):
    rng = random.Random(seed); out = []
    with tempfile.TemporaryDirectory(dir='/dev/shm') as d:
        open(d + '/a.goal', 'w', newline='').write(program(rng, False)); open(d + '/e', 'w').close()
        for f, x in (('leg', ['--format', 'legacy']), ('v4', [])): subprocess.run([W + '/txt2bin', '-i', d + '/a.goal', '-o', d + '/' + f, '-c', d + '/e'] + x, env=ENV, check=True, capture_output=True)
        for name, opt in OPT.items():
            res = []
            for exe, f, extra in ((BASE, 'leg', []), (W, 'leg', []), (W, 'v4', []), (W, 'v4', ['--lazy-decoding'])):
                c = tempfile.mkdtemp(dir=d); p = subprocess.run([exe + '/LogGOPSim', '-f', d + '/' + f] + opt + extra, cwd=c, env=ENV, capture_output=True, text=True, errors='replace')
                res.append((p.returncode, norm(p.stdout), {os.path.basename(x): open(x, 'rb').read() for x in sorted(glob.glob(c + '/*'))}, p.stderr[-200:]))
            if res[0][0] != 0: out.append((name, 'upstream rc %d' % res[0][0], seed, res[0][3] + ' | ours rc %s' % [r[0] for r in res[1:]])); continue
            for r in res[1:]:
                a = r[1] == res[0][1]; b = r[2] == res[0][2]
                out.append((name, 'same' if a and b else 'DIFFERENT %s' % ([k for k in set(r[2]) | set(res[0][2]) if r[2].get(k) != res[0][2].get(k)] or 'stdout'), seed, '' if a else str([(x, y) for x, y in zip(r[1], res[0][1]) if x != y][:2])[:300]))
    return out
if __name__ == '__main__':
    n = collections.Counter(); ex = {}
    for o in mp.Pool(12).imap_unordered(one, range(5000, 5180)):
        for name, what, seed, e in o: n[name, what] += 1; ex.setdefault((name, what), (seed, e))
    for k, v in sorted(n.items()): print(v, *k, '' if k[1] == 'same' else ex[k])
