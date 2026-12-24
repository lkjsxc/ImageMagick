"""Old and new magick must give the same pixels and the same 'Changed' counts."""
import subprocess, sys, random, os, struct, concurrent.futures as cf
old, new, seed, count = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
rnd = random.Random(seed); W = f'w{seed}'; os.makedirs(W, exist_ok=True)
F = ['-define', 'quantum:format=floating-point', '-depth', '32']
def run(exe, a):
    p = subprocess.run([exe] + a, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300)
    return p.returncode, p.stdout, p.stderr.replace(exe.encode(), b'')
inputs = []
sizes = [(1,1),(3,2),(1,40),(50,1),(17,33),(37,29),(64,32),(70,65),(131,97)]
kinds = {'gray': ['-colorspace','Gray'], 'rgb': [], 'rgba': ['(','-clone','0','-colorspace','Gray','-negate',')','-compose','CopyOpacity','-composite'],
 'cmyk': ['-colorspace','CMYK'], 'pal': ['-colors','13','-type','Palette'], 'bilevel': ['-colorspace','Gray','-threshold','50%'],
 'wide': ['-evaluate','multiply','3','-evaluate','subtract','70%']}
for w,h in sizes:
    for k,ops in kinds.items():
        f = f'{W}/{k}-{w}x{h}.miff'
        r = run(old, ['-size',f'{w}x{h}','-seed',str(seed),'xc:gray50','+noise','Random',*ops,*F,f])
        assert r[0] == 0, r
        inputs.append(f)
# infinities and NaN, which only HDRI builds can hold
Z = ['(','+clone','-black-threshold','85%','-evaluate','multiply','1e39']
for w,h in [(23,19),(40,37)]:
    for k,ops in {'inf': Z+[')'], 'nan': Z+['-evaluate','multiply','0',')'], 'neginf': Z+['-evaluate','multiply','-1',')']}.items():
        # made inside the command under test, as the readers replace them
        ops = ['-size',f'{w}x{h}','-seed',str(seed),'xc:gray50','+noise','Random',*ops,'-define','compose:clamp=off','-compose','Plus','-composite','+compose']
        inputs += [('RAW', ops)]*3
        d = run(old, [*ops,*F,'-endian','LSB','rgb:-'])[1]
        v = struct.unpack(f'<{len(d)//4}f', d); print(k, 'nan', sum(x != x for x in v), 'inf', sum(abs(x) == float('inf') for x in v), 'huge', sum(abs(x) > 1e30 for x in v), 'of', len(v))
def user():
    w, h = rnd.choice([1,2,3,5,8,13,21]), rnd.choice([1,2,3,5,8,13])
    d = rnd.random()
    v = ' '.join(','.join('nan' if rnd.random() < .1 else rnd.choice(['0.5','0.49','0.51','-1','2']) if rnd.random() < .1 else '1' if rnd.random() < d else '0' for _ in range(w)) for _ in range(h))
    if 'nan' == v.replace(',',' ').replace('nan','').strip() or not v.strip(): v = '1'
    return f'{w}x{h}+{rnd.randrange(w)}+{rnd.randrange(h)}: {v}'
named = ['Diamond','Diamond:4','Square','Square:2','Square:9','Disk','Disk:1.5','Disk:7.3','Disk:15.5','Octagon:5','Plus:3','Cross:4','Ring:2,5','Ring:6,9.5',
 'Rectangle:7x3+1+1','Rectangle:1x17','Rectangle:33x1','Rectangle:2x2+0+1','Rectangle:40x3+39+0','Unity','Disk:40','Peaks:2,4','Corners','LineEnds','Edges']
methods = ['Erode','Dilate']*4 + ['Open','Close','Smooth','EdgeIn','EdgeOut','Edge','TopHat','BottomHat'] + ['HitAndMiss','Thinning','Thicken','Convolve','Correlate','ErodeIntensity','DilateIntensity']
def case():
    i = rnd.choice(inputs); a = list(i[1]) if isinstance(i, tuple) else [i]
    a = ['-limit','thread',rnd.choice(['1','3','4'])] + a + ['-virtual-pixel', rnd.choice(['edge','edge','mirror','tile','black','white','transparent','background'])]
    if rnd.random() < .15: a += ['-write-mask', f'{W}/gray-37x29.miff']
    if rnd.random() < .3: a += ['-channel', rnd.choice(['R','G','A','RGBA','RB','K'])]
    m = rnd.choice(methods); it = rnd.choice(['','','','',':2',':5',':-1' if m in ('Erode','Dilate') else ':2'])
    return a + ['-define','debug=true','-morphology', m+it, user() if rnd.random() < .5 else rnd.choice(named), '+channel', *F, 'miff:-']
def one(a):
    try: x, y = run(old, a), run(new, a)
    except subprocess.TimeoutExpired: return 'timeout', a
    c = lambda o: o[o.find(b'\n:\x1a')+3:] if b'\n:\x1a' in o else o
    if x[0] != y[0] or c(x[1]) != c(y[1]) or x[2] != y[2]: return 'DIFF', a, x[0], y[0], x[2][-300:], y[2][-300:]
    changed = x[1] and b'Changed 0\n' not in x[2]
    return ('same-changed' if changed else 'same-unchanged') if x[0] == 0 else 'same-error', a
from collections import Counter
C = Counter(); err = Counter()
with cf.ThreadPoolExecutor(4) as ex:
    for r in ex.map(one, [case() for _ in range(count)]):
        C[r[0]] += 1
        if r[0] in ('DIFF','timeout') and C[r[0]] <= 12: print(r)
print(dict(C), 'expected', count); sys.exit(bool(C['DIFF'] or C['timeout'] or sum(C.values()) != count or C['same-changed'] < count//3))
