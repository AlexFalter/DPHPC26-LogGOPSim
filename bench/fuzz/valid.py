"""Random valid GOAL programs through upstream and through every reader, encoding, decoder and mode of our
build; everything must give upstream's output. See README.md.

usage: valid.py SECONDS SEED BUILD_DIR [TXT2BIN_WITH_CUDA]
Upstream's programs come from $BENCH_WORK/build/base (default ~/lgs-bench; made by bench/build.sh)."""
import os, random, subprocess, sys, tempfile, time, multiprocessing as mp, re, collections
BASE = os.environ.get('BENCH_WORK', os.path.expanduser('~/lgs-bench')) + '/build/base'
OURS = sys.argv[3]; GPU = sys.argv[4] if len(sys.argv) > 4 else None
ENV = {**os.environ, 'ASAN_OPTIONS': 'detect_leaks=0:abort_on_error=0:exitcode=77', 'UBSAN_OPTIONS': 'print_stacktrace=1:halt_on_error=1:exitcode=78',
       'LOGGOPSIM_JIT_CACHE': '/dev/shm/fuzz-jit-%d' % os.getuid()}

def program(rng, big):
    P = rng.choice([1, 2, 2, 3, 5, 8, 17]); n = rng.choice([0, 3, 10, 40, 150]) if not big else rng.choice([400, 3000])
    cpus = rng.choice([1, 1, 2, 4, 200]); nics = rng.choice([1, 1, 2, 250])
    rndv = rng.random() < .4                      # one protocol per program: upstream mixes them up otherwise (its known bug)
    ops = [[] for _ in range(P)]; deps = [[] for _ in range(P)]
    fan = rng.choice([0, 1, 2, 6]); contention = rng.random() < .5; tagm = rng.choice(['one', 'few', 'unique', 'huge'])
    def add(r, body, calc):
        i = len(ops[r]); lab = 'l%d' % (i + 1)
        if i and not (contention and rng.random() < .6):
            for t in rng.sample(range(i), min(i, rng.randint(0, fan))):
                deps[r].append('%s %s l%d' % (lab, 'irequires' if rng.random() < .3 else 'requires', t + 1))
        a = ''
        if cpus > 1 or rng.random() < .1: a += ' cpu %d' % rng.randrange(cpus)
        if nics > 1 and not calc: a += ' nic %d' % rng.randrange(nics)
        ops[r].append((lab, body + a))
    k = 0
    for _ in range(n):
        if P == 1 or rng.random() < .3:
            add(rng.randrange(P), 'calc %d' % rng.choice([0, 1, 7, 500, 1500, 10**6, 2**33]), True); continue
        a, b = rng.randrange(P), rng.randrange(P)  # may be the same rank
        size = rng.choice([65536, 70000, 10**6, 2**31]) if rndv else rng.choice([0, 1, 8, 1024, 65535])
        k += 1; tag = {'one': 0, 'few': rng.randrange(4), 'unique': k, 'huge': rng.choice([2**31, 2**32 - 2, 1])}[tagm]
        add(a, 'send %db to %d tag %d' % (size, b, tag), False)
        w = rng.random()
        add(b, 'recv %db from %d tag %d' % (size, -1 if w < .1 else a, -1 if .05 < w < .15 else tag), False)
    out = ['num_ranks %d' % P]
    crlf = rng.random() < .1
    for r in range(P):
        body = [l + ': ' + t for l, t in ops[r]]; d = deps[r]
        out.append(rng.choice(['rank %d {', 'rank %d  {', '\nrank %d {', '// c\nrank %d {']) % r)
        if rng.random() < .3 and d:               # dependencies between the operations
            pos = {l: i for i, (l, _) in enumerate(ops[r])}; per = collections.defaultdict(list)
            for x in d: per[max(pos[x.split()[0]], pos[x.split()[2]])].append(x)
            m = []
            for i, x in enumerate(body): m.append(x); m += per[i]
            body, d = m, []
        out += body + d + ['}']
        if rng.random() < .1: out.append('')
    return ('\r\n' if crlf else '\n').join(out) + '\n'

def sh(a, env=None):
    p = subprocess.run(a, capture_output=True, text=True, env=env or ENV, timeout=300); return p.returncode, p.stdout, p.stderr
def clean(o): return [l for l in o.splitlines() if not l.startswith('PERFORMANCE')]

def one(args):
    seed, big, end = args
    if time.time() > end: return None
    rng = random.Random(seed); bad = []; n = 0
    with tempfile.TemporaryDirectory(dir='/dev/shm') as d:
        text = program(rng, big); g = d + '/a.goal'; open(g, 'w', newline='').write(text)
        empty = d + '/e.toml'; open(empty, 'w').write('')
        def note(what, extra=''): bad.append((seed, big, what, extra[-1500:]))
        rc0, o0, e0 = sh([BASE + '/txt2bin', '-i', g, '-o', d + '/base'])
        T = [OURS + '/txt2bin', '-i', g, '-c', empty]
        rc, o, e = sh(T + ['-o', d + '/leg', '--format', 'legacy', '-t', str(rng.choice([1, 3]))])
        if rc or rc0: note('convert rc base %d ours %d' % (rc0, rc), e0 + e); 
        if rc: return n, bad
        base_leg = open(d + '/base', 'rb').read() if rc0 == 0 else None
        if base_leg is not None and base_leg != open(d + '/leg', 'rb').read(): note('legacy file differs')
        for enc in ['auto', 'offset', 'dictionary', 'renumber', 'auto-renumber']:
            ref = None
            modes = [('parse-once', {}, []), ('parse-each-pass', {}, []), ('scan-cpu', {}, []), ('auto', {}, []), ('scan-cpu', {'TXT2BIN_FORCE_DISK_SCAN': '1'}, []),
                     ('auto', {}, ['--memory-limit', rng.choice(['1', '2K', '40K', '1M'])])]
            if GPU: modes.append(('gpu', {}, []))
            for read, env, extra in modes:
                exe = T if read != 'gpu' else [GPU] + T[1:]
                a = exe + ['-o', d + '/v4', '--encoding', enc, '--read', 'scan-gpu' if read == 'gpu' else read, '-t', str(rng.choice([1, 2, 5]))] + extra
                rc, o, e = sh(a, {**ENV, **env}); n += 1
                if rc: note('v4 %s %s %s rc %d' % (enc, read, extra, rc), e); continue
                b = open(d + '/v4', 'rb').read()
                key = b
                if extra and enc != 'offset': # a small limit may drop dictionaries: compare what is simulated instead
                    open(d + '/v4.small-' + enc, 'wb').write(b); continue
                if ref is None: ref = b; open(d + '/v4.' + enc, 'wb').write(b)
                elif key != ref: note('v4 %s %s %s %s differs' % (enc, read, env, extra))
        par = rng.choice([[], ['-S', '100'], ['-L', '0', '-o', '0', '-g', '0', '-G', '0'], ['-L', '7', '-o', '3', '-g', '11', '-G', '2', '-O', '1'], ['-g', '3000', '-G', '1', '-O', '6']])
        # -S 100 with sizes on both sides of it is fine: the receive has the size of the send unless wildcards mix them
        if par[:1] == ['-S'] and '-1' in text: par = []
        rcb, ob, eb = sh([BASE + '/LogGOPSim', '-f', d + '/base'] + par) if base_leg is not None else (None, '', '')
        ref = clean(ob); up = rcb is not None and rcb >= 0
        if not up: # upstream crashed: our own legacy run with one decoder is the reference
            rcb, ob, eb = sh([OURS + '/LogGOPSim', '-f', d + '/leg'] + par, {**ENV, 'LOGGOPSIM_DECODER': 'plan'}); ref = clean(ob); bad.append((seed, big, 'UPSTREAM CRASH', text[:300]))
            if rcb != 0 and 'incomplete' not in eb: note('ours rc %s where upstream crashed' % rcb, eb)
        files = ['leg', 'v4.auto', 'v4.offset', 'v4.dictionary', 'v4.renumber', 'v4.auto-renumber'] + [f for f in os.listdir(d) if f.startswith('v4.small')]
        for f in files:
            for dec, lazy in [('plan', 0), ('plan', 1), ('auto', rng.randrange(2)), ('orc', rng.randrange(2))] + ([('jit', 0)] if rng.random() < .15 else []):
                if f == 'leg' and dec != 'plan': continue
                rc, o, e = sh([OURS + '/LogGOPSim', '-f', d + '/' + f] + par + (['--lazy-decoding'] if lazy else []), {**ENV, 'LOGGOPSIM_DECODER': dec}); n += 1
                c = clean(o)
                if 'renumber' in f: c = [re.sub(r'tag: -?\d+', 'tag', x) for x in c]; r = [re.sub(r'tag: -?\d+', 'tag', x) for x in ref]
                else: r = ref
                # Our simulator exits with 1 when the simulation is incomplete; upstream says so only in its output.
                stuck = rc == 1 and 'simulation is incomplete' in e
                if stuck and ('never matched' in e) != any('queue on host' in x for x in r): note('wrong reason for exit 1', e)
                if stuck: rc = 0
                elif any('queue on host' in x for x in r): note('unmatched messages but rc %s' % rc, e)
                if rc != (0 if rcb == 1 and 'incomplete' in eb else rcb) or c != r: note('simulate %s %s lazy%d %s rc %s/%s' % (f, dec, lazy, par, rcb, rc), e + '\n'.join(c[:5]) + '\n--- upstream\n' + '\n'.join(r[:5]))
        if any(b[2] != 'UPSTREAM CRASH' for b in bad): open('/dev/shm/fuzz-bad-%d.goal' % seed, 'w', newline='').write(text)
    return n, bad

if __name__ == '__main__':
    end = time.time() + float(sys.argv[1]); s0 = int(sys.argv[2]); total = cases = 0; seen = collections.Counter(); ex = {}
    with mp.Pool(int(os.environ.get('JOBS', '12'))) as pool:
        def jobs():
            for s in range(s0, s0 + 20000): yield (s, s % 25 == 0, end)
        for r in pool.imap_unordered(one, jobs(), chunksize=1):
            if r is None: continue
            n, bad = r; total += n; cases += 1
            for b in bad:
                k = re.sub(r"\[.*?\]", '[]', b[2]); seen[k] += 1; ex.setdefault(k, b)
    print('programs', cases, 'comparisons', total, 'findings', sum(seen.values()))
    for k, v in seen.most_common(14): print('==', v, k, 'seed', ex[k][0], '\n', ex[k][3][-900:])
