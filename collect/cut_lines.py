# Messages of several lines cut into their lines (cut.py), each line with its words: the lines
# are read by a model, and what was read is laid against the known text of the message. A line
# is kept only where both of its ends fall on characters read right and the reading fits; its
# label is the known text, so it is right also where the model misread inside the line.
#   cut_lines.py <folder of pieces> <out folder>      (PPOCR_REC_DIR: the model that reads)
# Prints numbers only.
import sys, os, json, collections, difflib, shutil, numpy
sys.path.insert(0, '/srv'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import server, cut
from PIL import Image
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out + '/crops', exist_ok=True)
rows = [json.loads(l) for l in open(src + '/data.jsonl', encoding='utf-8')]
rows = [r for r in rows if r['kind'] == 'message' and os.path.exists(f"{src}/crops/{r['file']}")]
one, step = {}, {}
for p in {r['pass'] for r in rows}:
    h = collections.Counter(r['height'] for r in rows if r['pass'] == p and len(r['text']) <= 6 and '\n' not in r['text']); one[p] = h.most_common(1)[0][0] if h else 60
    two = collections.Counter(r['height'] for r in rows if r['pass'] == p and 1.5 * one[p] < r['height'] < 2.2 * one[p]); step[p] = (two.most_common(1)[0][0] - one[p]) if two else round(one[p] * 0.82)
squash = lambda s: ''.join(s.split()); count = collections.Counter()
with open(out + '/data.jsonl', 'w', encoding='utf-8') as index:
    for r in rows:
        p = r['pass']; T = r['text']
        if not (r['height'] > 1.25 * one[p] or '\n' in T): continue
        count['messages of several lines'] += 1
        pic = Image.open(f"{src}/crops/{r['file']}"); boxes = cut.lines_of(pic, step[p])
        if len(boxes) < 2: count['messages not cut'] += 1; continue
        pieces = cut.pieces_of(pic, boxes, step[p])
        with server.TURN: reads = [squash(o['rec_text']) for o in server.LINE.predict(input=[numpy.asarray(x)[:, :, ::-1].copy() for x in pieces], batch_size=16)]
        idx = [i for i, c in enumerate(T) if not c.isspace()]; t = ''.join(T[i] for i in idx); read = ''.join(reads)
        to = {}
        for b in difflib.SequenceMatcher(None, t, read, autojunk=False).get_matching_blocks():
            for k in range(b.size): to[b.b + k] = b.a + k
        ends = [0]; at = 0
        for i, one_read in enumerate(reads):
            at += len(one_read)
            if i == len(reads) - 1: ends.append(len(t) if (at - 1) in to and to[at - 1] == len(t) - 1 else None)
            else: ends.append(to[at] if at in to and (at - 1) in to and to[at] == to[at - 1] + 1 else None)
        if 0 not in to or to.get(0) != 0: ends[0] = None
        for i, piece in enumerate(pieces):
            count['lines'] += 1; a, b = ends[i], ends[i + 1]
            if a is None or b is None or b <= a: count['lines whose ends are not sure'] += 1; continue
            label = T[idx[a]:idx[b - 1] + 1].strip()
            if '\n' in label or difflib.SequenceMatcher(None, squash(label), reads[i], autojunk=False).ratio() < 0.8: count['lines that do not fit'] += 1; continue
            name = f"{os.path.splitext(r['file'])[0]}_l{i}.png"; piece.save(f'{out}/crops/{name}')
            index.write(json.dumps({'file': name, 'kind': 'line', 'text': label, 'chat': r['chat'], 'pass': p, 'width': piece.width, 'height': piece.height, 'lines': 1}, ensure_ascii=False) + '\n')
            count['lines kept'] += 1; count['  of them read wrong by the model (the label mends it)'] += squash(label) != reads[i]; count['  of them longer than 25'] += len(label) > 25
if os.path.exists(src + '/left_out.txt'): shutil.copy(src + '/left_out.txt', out + '/left_out.txt')
for k, v in count.items(): print(f'{v:6d}  {k}')
