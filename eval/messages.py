# One model judged: single lines held back, and whole messages with their lines cut by cut.py. Numbers only.
#   messages.py <eval jsonl> <data folder> <folder of lists>     (PPOCR_REC_DIR: the model)
import sys, os, json, glob, collections, difflib, unicodedata, numpy
sys.path.insert(0, '/srv'); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'collect')); import server, cut
from PIL import Image
base = sys.argv[2]
squash = lambda s: ''.join(s.split()); fold = lambda s: unicodedata.normalize('NFKC', squash(s))
sp = lambda c: 0xE000 <= ord(c) <= 0xF8FF or ord(c) >= 0x1F000 or 0x2600 <= ord(c) <= 0x27BF or ord(c) in (0xFE0F, 0x200D)
bare = lambda s: ''.join(c for c in fold(s) if not sp(c))
def rec(pictures):
    # one line at a time, as a reader asks: in a batch the short lines are padded to the longest, and read worse
    with server.TURN: return [server.LINE.predict(input=numpy.asarray(p.convert('RGB'))[:, :, ::-1].copy(), batch_size=1)[0]['rec_text'] for p in pictures]
print('MODEL', os.environ.get('PPOCR_REC_DIR'))
for path in sorted(glob.glob(sys.argv[3] + '/val_*.txt')):
    if path.endswith('val_list.txt'): continue
    lines = [l.rstrip('\n').split('\t', 1) for l in open(path, encoding='utf-8') if '\t' in l]
    if len(lines) > 2500: lines = lines[:2500]
    got = rec([Image.open(f'{base}/{f}') for f, _ in lines])
    n = len(lines); long = [(t, g) for (_, t), g in zip(lines, got) if len(t) > 25]
    print(f"lines {os.path.basename(path)[4:-4]:12s} n {n:5d} exact {100 * sum(g.strip() == t.strip() for (_, t), g in zip(lines, got)) / n:5.1f}%  but spaces and width {100 * sum(fold(g) == fold(t) for (_, t), g in zip(lines, got)) / n:5.1f}%  | longer than 25: n {len(long)} right {100 * sum(fold(g) == fold(t) for t, g in long) / max(len(long), 1):.0f}%", flush=True)
rows = [json.loads(l) for l in open(sys.argv[1], encoding='utf-8')]; rows = [r for r in rows if r['kind'] == 'message']
one, step = {}, {}
for p in {r['pass'] for r in rows}:
    h = collections.Counter(r['height'] for r in rows if r['pass'] == p and len(r['text']) <= 6 and '\n' not in r['text']); one[p] = h.most_common(1)[0][0]
    two = collections.Counter(r['height'] for r in rows if r['pass'] == p and 1.5 * one[p] < r['height'] < 2.2 * one[p]); step[p] = (two.most_common(1)[0][0] - one[p]) if two else round(one[p] * 0.82)
stat = collections.defaultdict(collections.Counter); pairs = collections.Counter()
for r in rows:
    pic = Image.open(f"{base}/{r['file']}"); p = r['pass']; truth = r['text']
    many = 'several' if r['height'] > 1.25 * one[p] or '\n' in truth else 'one'
    boxes = cut.lines_of(pic, step[p])
    read = server.joined(list(zip(boxes, rec(cut.pieces_of(pic, boxes, step[p]))))) if boxes else ''
    src = 'chrome' if r['file'].startswith('chrome') else 'android'
    for key in ((src, many), (src, 'all')):
        c = stat[key]; c['n'] += 1; c['exact'] += read == truth; c['fold'] += fold(read) == fold(truth); c['bare'] += bare(read) == bare(truth)
    if src == 'android' and fold(read) != fold(truth):
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, fold(truth), fold(read), autojunk=False).get_opcodes():
            if op != 'equal' and max(i2 - i1, j2 - j1) <= 2: pairs[(fold(truth)[i1:i2], fold(read)[j1:j2])] += 1
for key in sorted(stat):
    c = stat[key]; n = c['n']; print(f"messages {key[0]:8s} {key[1]:8s} n {n:5d} exact {100 * c['exact'] / n:5.1f}%  but spaces and width {100 * c['fold'] / n:5.1f}%  and but emoji {100 * c['bare'] / n:5.1f}%")
print('android, short changes:', '  '.join(f'[{a}]->[{b}] {v}' for (a, b), v in pairs.most_common(24)))
