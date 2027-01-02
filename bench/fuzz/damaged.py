"""Damaged input. text: every reader must agree with the parser on a mutated GOAL file, in result and
message. binary: the simulator must end with a result or an error on a mutated trace, never crash. See README.md.

usage: damaged.py SECONDS SEED BUILD_DIR text|binary [TXT2BIN_WITH_CUDA]"""
import os, random, subprocess, sys, tempfile, time, multiprocessing as mp, collections, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv, A = [sys.argv[0], '0', '0', sys.argv[3]], sys.argv
from valid import program, ENV
OURS = A[3]; MODE = A[4]; GPU = A[5] if len(A) > 5 else None

def sh(a, env, t=60):
    try: p = subprocess.run(a, capture_output=True, env=env, timeout=t)
    except subprocess.TimeoutExpired: return 'timeout', b'', b''
    return p.returncode, p.stdout, p.stderr

TOK = [b'//', b'/*', b'*/', b'-1', b'-', b'1', b' ', b'\t', b'\r', b'\n', b'{', b'}', b'rank ', b'num_ranks 3', b'requires', b'irequires', b':', b'l1', b'l2', b'cpu 1', b'cpu 256', b'tag -1',
       b'nic 2', b'tag 4294967295', b'tag 4294967296', b'18446744073709551615', b'18446744073709551616', b'b', b'_', b'calc 5', b'L9: calc 1', b'\x00', b'\xff', b'l1 requires l2', b'send 8b to 0', b'tag -01', b'0']
def mutate_text(rng, t):
    t = bytearray(t)
    for _ in range(rng.choice([1, 1, 1, 2, 4])):
        k = rng.randrange(7); i = rng.randrange(len(t) + 1)
        lines = bytes(t).split(b'\n')
        if k == 0: t[i:i] = rng.choice(TOK)
        elif k == 1 and t: del t[i:i + rng.choice([1, 1, 2, 5])]
        elif k == 2 and t: t[i:i + rng.choice([1, 2])] = rng.choice(TOK)
        elif k == 3: a, b = rng.randrange(len(lines)), rng.randrange(len(lines)); lines[a], lines[b] = lines[b], lines[a]; t = bytearray(b'\n'.join(lines))
        elif k == 4: a = rng.randrange(len(lines)); lines.insert(rng.randrange(len(lines)), lines[a]); t = bytearray(b'\n'.join(lines))
        elif k == 5: del lines[rng.randrange(len(lines))]; t = bytearray(b'\n'.join(lines))
        else: a = rng.randrange(len(lines)); lines[a] = lines[a] + rng.choice([b' ', b' // x', b'//', b' }', b'\r', b' /* y */', b'\t\t']); t = bytearray(b'\n'.join(lines))
    return bytes(t)

def text(a):
    seed, end = a
    if time.time() > end: return None
    rng = random.Random(seed); bad = []; n = 0
    with tempfile.TemporaryDirectory(dir='/dev/shm') as d:
        t = mutate_text(rng, program(rng, False).encode()); g = d + '/a.goal'; open(g, 'wb').write(t); open(d + '/e.toml', 'w').close()
        res = {}
        M = [('parse-once', {}, []), ('parse-each-pass', {}, []), ('scan-cpu', {}, []), ('auto', {}, []), ('disk', {'TXT2BIN_FORCE_DISK_SCAN': '1'}, []), ('parse-t1', {}, ['-t', '1']), ('legacy', {}, [])]
        if GPU: M.append(('gpu', {}, []))
        for m, env, extra in M:
            out = d + '/' + m; exe = GPU if m == 'gpu' else OURS + '/txt2bin'
            read = {'disk': 'scan-cpu', 'gpu': 'scan-gpu', 'parse-t1': 'parse-once'}.get(m, m)
            a = [exe, '-i', g, '-o', out, '-c', d + '/e.toml'] + (['--format', 'legacy'] if m == 'legacy' else ['--read', read]) + (extra or ['-t', '3'])
            rc, o, e = sh(a, {**ENV, **env}); n += 1
            b = open(out, 'rb').read() if rc == 0 else None
            msg = [l for l in e.decode(errors='replace').splitlines() if l.startswith('txt2bin:')][-1:]
            res[m] = (rc, b, msg)
            if rc not in (0, 1): bad.append((seed, 'text crash %s rc %s' % (m, rc), e.decode(errors='replace')[-1500:]))
        p = res['parse-once']
        for m, r in res.items():
            if m == 'legacy':
                if r[0] != p[0]: bad.append((seed, 'legacy rc %s, parse-once rc %s' % (r[0], p[0]), str(r[2]) + str(p[2])))
            elif r[0] != p[0] or r[1] != p[1]: bad.append((seed, 'text %s differs from parse-once (rc %s/%s)' % (m, r[0], p[0]), str(r[2]) + str(p[2])))
            elif r[0] == 1 and r[2] != p[2]: bad.append((seed, 'other message in %s' % m, str(r[2]) + str(p[2])))
        if bad: open('/dev/shm/fuzz-text-%d.goal' % seed, 'wb').write(t)
    return n, bad

def binary(a):
    seed, end = a
    if time.time() > end: return None
    rng = random.Random(seed); bad = []; n = 0
    with tempfile.TemporaryDirectory(dir='/dev/shm') as d:
        g = d + '/a.goal'; open(g, 'w', newline='').write(program(rng, False)); open(d + '/e.toml', 'w').close()
        for enc in rng.sample(['legacy', 'auto', 'offset', 'dictionary', 'renumber'], 2):
            f = d + '/x'
            rc, o, e = sh([OURS + '/txt2bin', '-i', g, '-o', f, '-c', d + '/e.toml', '-t', '1'] + (['--format', 'legacy'] if enc == 'legacy' else ['--encoding', enc]), ENV)
            if rc: bad.append((seed, 'convert rc %s' % rc, e.decode()[-800:])); continue
            orig = open(f, 'rb').read()
            for j in range(12):
                b = bytearray(orig)
                for _ in range(rng.choice([1, 1, 2, 5])):
                    if not b: break
                    k = rng.randrange(6); i = rng.randrange(min(len(b), rng.choice([64, 400, 10**9])))
                    if k == 0: b[i] ^= 1 << rng.randrange(8)
                    elif k == 1: b[i] = rng.choice([0, 1, 0x7f, 0x80, 0xff])
                    elif k == 2: del b[i:]
                    elif k == 3: b[i:i] = bytes(rng.randrange(256) for _ in range(rng.choice([1, 8])))
                    elif k == 4: del b[i:i + rng.choice([1, 4, 8])]
                    else: b[i:i + 4] = rng.choice([b'\xff' * 4, b'\0' * 4, b'\1\0\0\0', b'\0\0\0\x80'])
                x = d + '/m'; open(x, 'wb').write(b)
                rc, o, e = sh([OURS + '/LogGOPSim', '-f', x] + (['--lazy-decoding'] if rng.random() < .5 else []), {**ENV, 'LOGGOPSIM_DECODER': rng.choice(['plan', 'plan', 'orc'])}, 20); n += 1
                if rc not in (0, 1):
                    e = e.decode(errors='replace'); m = re.search(r'(ERROR: AddressSanitizer: \S+|runtime error: [^\n]*|allocation-size-too-big|Assertion[^\n]*)', e)
                    fr = re.findall(r'#\d+ \S+ in (\S+?)[ (].*?/src/(\S+)', e)[:3]
                    kind = 'binary %s rc %s %s %s' % (enc == 'legacy' and 'legacy' or 'v4', rc, re.sub(r'\d{4,}|0x\w+', 'N', m.group(1)) if m else '', fr[:1])
                    bad.append((seed, kind, e[-1800:])); open('/dev/shm/fuzz-bin-%d-%d.bin' % (seed, j), 'wb').write(b)
    return n, bad

if __name__ == '__main__':
    end = time.time() + float(A[1]); total = cases = 0; seen = collections.Counter(); ex = {}
    with mp.Pool(int(os.environ.get('JOBS', '12'))) as pool:
        def jobs():
            for s in range(int(A[2]), int(A[2]) + 50000): yield (s, end)
        for r in pool.imap_unordered(text if MODE == 'text' else binary, jobs(), chunksize=1):
            if r is None: continue
            n, bad = r; total += n; cases += 1
            for b in bad: seen[b[1]] += 1; ex.setdefault(b[1], b)
    print(MODE, 'cases', cases, 'runs', total, 'findings', sum(seen.values()))
    for k, v in seen.most_common(16): print('==', v, k, 'seed', ex[k][0], '\n', ex[k][2][-700:])
