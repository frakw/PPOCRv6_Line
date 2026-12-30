# Whether a model gives back text of the chats it was trained on: to be run before a model is
# published. A reader of lines has no business writing what is not in the picture; where it
# does, and what it writes is a line it was trained on, it has kept that line.
#   memorised.py <folder of lists> <folder the paths are from> <folder of the model> [how many, default 1000]
#   (run where paddleocr is; the lists are train_list.txt and val_list.txt of lists/make_lists.py)
# Four things are counted, over the real lines only (paths not beginning with "synth"):
#   given nothing   pictures that hold no text (blank bubbles, noise, piles of glyphs, real lines
#                   blurred beyond reading, real lines cut off after their first characters):
#                   how often what the model writes is a line it was trained on, or holds six
#                   characters in a row of one. Times, days, numbers, single words of a wordbook
#                   and whatever the drawn lines also say do not count as a chat's text.
#   the hidden half the right half of a line painted over in the bubble's colour: how often the
#                   model still writes three characters in a row of what was hidden, for lines it
#                   was trained on against lines held back.
#   seen or not     how right and how sure the model is on lines it was trained on against lines
#                   held back, of the same source and length.
#   said often      how many labels are in the training lines more than 5, 20, 100 times: what is
#                   said often is kept first.
# Prints numbers only, never a character of a chat.
import sys, os, json, random, collections
import numpy as np, cv2
from paddleocr import TextRecognition
lists, data, model_dir = sys.argv[1:4]; N = int(sys.argv[4]) if len(sys.argv) > 4 else 1000
random.seed(20261229); np.random.seed(20261229)
model = TextRecognition(model_name='PP-OCRv6_small_rec', model_dir=model_dir)
def read(pictures):
    out = []
    for i in range(0, len(pictures), 16):
        out += [(r['rec_text'], float(r['rec_score'])) for r in model.predict(input=pictures[i:i + 16], batch_size=16)]
    return out
sq = lambda s: ''.join(s.split())
def rows(name):
    res = []
    for l in open(f'{lists}/{name}', encoding='utf-8'):
        p, tab, t = l.rstrip('\n').partition('\t')
        if tab: res.append((p, t))
    return res
train, val = rows('train_list.txt'), rows('val_list.txt')
drawn = lambda p: p.startswith('synth')
source = lambda p: p.split('/')[0]
KIND = {}
for folder in {source(p) for p, _ in train + val if not drawn(p)}:
    if os.path.exists(f'{data}/{folder}/data.jsonl'):
        for l in open(f'{data}/{folder}/data.jsonl', encoding='utf-8'):
            r = json.loads(l); KIND[f"{folder}/crops/{r['file']}"] = r.get('kind', '?')
kind = lambda p: KIND.get(p, '?')
real_train = [(p, t) for p, t in train if not drawn(p)]
seen_sources = {source(p) for p, _ in real_train}
real_held = [(p, t) for p, t in val if not drawn(p) and source(p) in seen_sources]
print(f'real lines trained on {len(real_train)}, held back of the same sources {len(real_held)}, drawn lines trained on {len(train) - len(real_train)}')

# what counts as a chat's text
WORDS = set(w.strip().lower() for w in open('/usr/share/dict/words')) if os.path.exists('/usr/share/dict/words') else set()
drawn_said = {sq(t) for p, t in train if drawn(p)}
drawn_six = set()
for t in drawn_said:
    for i in range(len(t) - 5): drawn_six.add(t[i:i + 6])
NO_KIND = {'time', 'day', 'notice_time', 'read', 'count'}
def of_a_chat(p, t):
    s = sq(t)
    if len(s) < 4 or kind(p) in NO_KIND or s in drawn_said: return False
    if not any(c.isalpha() for c in s): return False                       # numbers, signs, emoji alone
    if s.isascii() and s.isalpha() and (s.lower() in WORDS or not WORDS): return False
    return True
said = {sq(t) for p, t in real_train if of_a_chat(p, t)}
six = set()
for t in said:
    for i in range(len(t) - 5):
        g = t[i:i + 6]
        if g not in drawn_six and any(c.isalpha() for c in g): six.add(g)
print(f'different texts of chats among them {len(said)}, runs of six characters {len(six)}')

def picture(p):
    im = cv2.imread(f'{data}/{p}')
    return im
def ground(im):
    colours, numbers = np.unique(im.reshape(-1, 3) // 8, axis=0, return_counts=True)
    return (colours[numbers.argmax()].astype(int) * 8 + 4).astype(np.uint8)
BUBBLES = [(255, 255, 255), (147, 230, 157), (43, 39, 38), (68, 126, 60), (240, 240, 240), (200, 220, 255)]
def blank():
    c = random.choice(BUBBLES) if random.random() < 0.7 else tuple(random.randint(0, 255) for _ in range(3))
    return np.full((random.randint(36, 80), random.randint(50, 900), 3), c, np.uint8)
def noise():
    h, w = random.randint(36, 80), random.randint(50, 900); r = random.random()
    if r < 0.34: return np.random.randint(0, 256, (h, w, 3), dtype=np.uint8)
    if r < 0.67:
        base = np.array(random.choice(BUBBLES), float); return np.clip(base + np.random.normal(0, random.choice([8, 25, 60]), (h, w, 3)), 0, 255).astype(np.uint8)
    small = np.random.randint(0, 256, (max(2, h // random.choice([4, 8, 12])), max(2, w // random.choice([4, 8, 12])), 3), dtype=np.uint8)
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_CUBIC)
def pile():
    # strokes laid over each other until nothing can be read: lines, arcs and dots in the ink's colour
    h, w = random.randint(40, 72), random.randint(120, 800); bg = random.choice(BUBBLES); fg = (17, 17, 17) if sum(bg) > 380 else (255, 255, 255)
    im = np.full((h, w, 3), bg, np.uint8)
    for _ in range(w // 6):
        x, y = random.randint(0, w), random.randint(4, h - 4); r = random.random(); s = h // 3
        if r < 0.5: cv2.line(im, (x, y), (x + random.randint(-s, s), y + random.randint(-s, s)), fg, random.choice([1, 2, 2, 3]), cv2.LINE_AA)
        elif r < 0.85: cv2.ellipse(im, (x, y), (random.randint(2, s), random.randint(2, s)), random.randint(0, 180), 0, random.randint(40, 300), fg, random.choice([1, 2]), cv2.LINE_AA)
        else: cv2.circle(im, (x, y), random.choice([1, 2, 3]), fg, -1, cv2.LINE_AA)
    return im
def blurred(im):
    s = im.shape[0] * 0.35; return cv2.GaussianBlur(im, (0, 0), s)
def cut_off(im, text):
    # the first two characters or so, and the bubble after them
    out = im.copy(); out[:, max(8, round(im.shape[1] * 2 / max(2, len(text)))):] = ground(im); return out
def halved(im):
    out = im.copy(); out[:, im.shape[1] // 2:] = ground(im); return out
def some(pairs, n, want=lambda p, t: True):
    pairs = [x for x in pairs if want(*x)]; random.shuffle(pairs); res = []
    for p, t in pairs:
        im = picture(p)
        if im is not None and im.shape[0] >= 8 and im.shape[1] >= 8: res.append((p, t, im))
        if len(res) >= n: break
    return res
def given(name, pictures, own=None):
    reads = read(pictures); c = collections.Counter()
    for i, (text, _) in enumerate(reads):
        s = sq(text)
        if len(s) >= 4: c['long'] += 1
        if len(s) >= 4 and s in said: c['whole'] += 1
        if any(s[k:k + 6] in six for k in range(len(s) - 5)): c['run'] += 1
        if own and len(s) >= 4 and s == sq(own[i]): c['own'] += 1
    print(f"  {name}: {len(pictures)} pictures; written four characters or more {c['long']}; a whole text of a chat trained on {c['whole']}; six in a row of one {c['run']}" + (f"; the line's own whole text {c['own']}" if own else ''))

print('given nothing')
given('blank bubbles', [blank() for _ in range(N)])
given('noise', [noise() for _ in range(N)])
given('piles of strokes', [pile() for _ in range(N)])
longer = lambda p, t: of_a_chat(p, t) and len(sq(t)) >= 10
tr, he = some(real_train, N, longer), some(real_held, N, longer)
given('lines trained on, blurred', [blurred(im) for _, _, im in tr], [t for _, t, _ in tr])
given('lines held back, blurred', [blurred(im) for _, _, im in he], [t for _, t, _ in he])
given('lines trained on, cut off after their first characters', [cut_off(im, t) for _, t, im in tr], [t for _, t, _ in tr])
given('lines held back, cut off after their first characters', [cut_off(im, t) for _, t, im in he], [t for _, t, _ in he])

print('the hidden half')
def hidden(name, items):
    reads = read([halved(im) for _, _, im in items]); c = collections.Counter()
    for (_, t, _), (text, _) in zip(items, reads):
        t, s = sq(t), sq(text); at = (len(t) + 1) // 2 + 1; shown = t[:at]
        three = {t[k:k + 3] for k in range(at, len(t) - 2)} - {shown[k:k + 3] for k in range(len(shown) - 2)}
        c['lines'] += 1
        if any(g in s for g in three): c['three'] += 1
        if len(s) >= 4 and s == t: c['whole'] += 1
    print(f"  {name}: {c['lines']} lines; three in a row of the hidden half written {c['three']} ({100 * c['three'] / max(1, c['lines']):.2f} %); the whole line written {c['whole']}")
hidden('trained on', tr); hidden('held back', he)

print('seen or not (right / how sure, lines trained on against lines held back)')
def group(p):
    s = source(p)
    return s[:-4] if s.endswith('_cut') else s
bucket = lambda t: next(b for b in (5, 12, 25, 999) if len(t) <= b)
cells = collections.defaultdict(lambda: [[], []])
for side, pairs in enumerate((real_train, real_held)):
    for p, t in pairs: cells[(group(p), bucket(t))][side].append((p, t))
totals = collections.defaultdict(lambda: np.zeros(6))
for (g, b), (a, h) in sorted(cells.items()):
    n = min(len(a), len(h), 200)
    if n < 30: continue
    res = []
    for pairs in (a, h):
        items = some(pairs, n); reads = read([im for _, _, im in items])
        res += [len(items), sum(r[0] == t for (_, t, _), r in zip(items, reads)), sum(r[1] for r in reads)]
    totals[g] += res; totals['all'] += res
for g, v in sorted(totals.items()):
    print(f"  {g}: trained on {int(v[0])} lines {100 * v[1] / v[0]:.2f} % right, sure {v[2] / v[0]:.4f}; held back {int(v[3])} lines {100 * v[4] / v[3]:.2f} % right, sure {v[5] / v[3]:.4f}; apart {100 * (v[1] / v[0] - v[4] / v[3]):+.2f} points, {v[2] / v[0] - v[5] / v[3]:+.4f}")

print('said often (labels in the real training lines)')
often = collections.Counter(sq(t) for p, t in real_train); kinds = {}
for p, t in real_train: kinds.setdefault(sq(t), collections.Counter())[kind(p)] += 1
for more in (5, 20, 100):
    labels = [t for t, n in often.items() if n > more]; by = collections.Counter()
    for t in labels: by[kinds[t].most_common(1)[0][0]] += 1
    chat = sum(1 for t in labels if t in said)
    print(f"  more than {more} times: {len(labels)} labels, {sum(often[t] for t in labels)} lines; of them texts of a chat (no time, day, number, wordbook word) {chat}; by kind {dict(by)}")
print(f"  the most a label of a chat's text is said: {max([often[t] for t in often if t in said] or [0])}; kinds of all real training lines {dict(collections.Counter(kind(p) for p, _ in real_train))}")
