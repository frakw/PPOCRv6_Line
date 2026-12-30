# The yardstick: how much of the held-back lines a reader can follow, and the strict number
# beside it. Read the way the service reads (the line in its own shape).
#   score.py <folder of lists> <folder the paths are from> <folder of a model> [another model ...]
#   (run where paddleocr is; the lists are the val_<source>.txt of lists/make_lists.py, and any
#    val_x_<kind>.txt put beside them)
# For every list and every model, three numbers:
#   characters  1 - (edit distance / length of the label), over the whole list, after folding
#   followed    the share of lines whose folded likeness to the label is 85 % or more
#               (likeness: 1 - edit distance / the longer of the two)
#   exact       the share of lines read as the label, character for character, spaces too
# Folding takes away what does not change what a person understands: forms of one character
# (NFKC: full and half width and the like), spaces, upper and lower case, characters drawn alike
# (0 O o, l I 1 |, twins among punctuation), and which emoji it is: any emoji, and LINE's own
# (U+FFFC), count as one sign, so "an emoji is here" is right and a missing one is still wrong.
# A model is judged by the first two; the exact number stays because it moves first when
# something goes wrong. With two or more models, each later one is set against the first: on how
# many lines "followed" was lost and won, which tells a change from noise.
# Last comes the exam by kind of exception, over the real held-back lines: lines with an emoji,
# with one of LINE's own, with Bopomofo, with an address, long ones, lines of 1 or 2 characters,
# each platform, and each colour of ground (dark, white or grey, green, blue, red to brown).
# The chats held back are fixed by held.txt, so the exam is the same from round to round.
# Prints numbers only.
import sys, os, glob, unicodedata
from paddleocr import TextRecognition
lists, data = sys.argv[1:3]; model_dirs = sys.argv[3:]
SIGN = '\ufffc'
def emoji(c):
    o = ord(c)
    return o >= 0x1F000 and not 0x1D400 <= o <= 0x1D7FF or 0x2600 <= o <= 0x27BF or 0x2300 <= o <= 0x23FF or 0x2B00 <= o <= 0x2BFF or c == SIGN
PART = lambda c: ord(c) in (0xFE0F, 0xFE0E, 0x200D, 0x20E3) or 0x1F3FB <= ord(c) <= 0x1F3FF or unicodedata.category(c) == 'Cf' and c != SIGN
TWINS = [('0Oo', '0'), ('lI1|｜︱', 'l'), ('。｡.', '.'), ('，,、､', ','), ('「『」』"“”〝〞', '"'), ("'‘’`´ˊˋ", "'"), ('～~〜', '~'), ('-－—–ー一_─ㄧ', '-'), ('…⋯', '…'), ('・·•･˙', '·'), ('ㄇ冂', '冂'), ('ㄈ匚', '匚'), ('ㄒT', 'T')]
TWIN = {c: to for chars, to in TWINS for c in chars}
def fold(s):
    s = ''.join(SIGN if emoji(c) else c for c in s if not PART(c))          # before NFKC, which would take some emoji apart
    s = unicodedata.normalize('NFKC', s).replace('...', '…')
    return ''.join(TWIN.get(c, c) for c in s if not c.isspace()).lower()     # twins before the case: I and l are twins, i is not
def distance(a, b):
    if a == b: return 0
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        last, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            last, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, last + (x != y))
    return row[-1]
def judge(label, read):
    a, b = fold(label), fold(read); d = distance(a, b)
    return d, len(a), d <= 0.15 * max(len(a), len(b)), read == label
paths = [p for p in sorted(glob.glob(lists + '/val_*.txt')) if os.path.basename(p) != 'val_list.txt']
tables = [[l.rstrip('\n').partition('\t') for l in open(p, encoding='utf-8')] for p in paths]
pictures = sorted({p for rows in tables for p, _, _ in rows})
reads = []
for d in model_dirs:
    model = TextRecognition(model_name='PP-OCRv6_small_rec', model_dir=d); got = {}
    for i in range(0, len(pictures), 16):
        for p, r in zip(pictures[i:i + 16], model.predict(input=[f'{data}/{p}' for p in pictures[i:i + 16]], batch_size=16)): got[p] = r['rec_text']
    reads.append(got); del model
print('models: ' + '; '.join(f'{i + 1} = {os.path.basename(os.path.normpath(d))}' for i, d in enumerate(model_dirs)))
print('each list: lines, then for each model characters % / followed % / exact %, then for each later model the lines "followed" lost and won against model 1')
def row(name, rows):
    if not rows: return
    out = []; followed = []
    for got in reads:
        j = [judge(t, got[p]) for p, _, t in rows]; followed.append([f for _, _, f, _ in j])
        out.append(f"{100 * max(0, 1 - sum(d for d, _, _, _ in j) / max(1, sum(n for _, n, _, _ in j))):.2f} / {100 * sum(f for _, _, f, _ in j) / len(j):.2f} / {100 * sum(e for _, _, _, e in j) / len(j):.2f}")
    change = ['-' + str(sum(a and not b for a, b in zip(followed[0], f))) + ' +' + str(sum(b and not a for a, b in zip(followed[0], f))) for f in followed[1:]]
    print(f"  {name}: {len(rows)} | " + ' | '.join(out) + (' | ' + ' , '.join(change) if change else ''))
real = {}
for path, rows in zip(paths, tables):
    name = os.path.basename(path)[4:-4]; row(name, rows)
    if not name.startswith('x_'): real.update({p: (p, s, t) for p, s, t in rows if not p.startswith('synth')})
row('all real lines', list(real.values()))
# The exam by kind of exception: the same real held-back lines, sorted by what makes a line hard.
# A line may count under several. The ground is the colour of the picture's rim.
import re, colorsys, collections
from PIL import Image
URL = re.compile(r'https?://|www\.|\.[a-z]{2,3}/|\.com\b')
PLATFORM = lambda p: next((name for start, name in (('phone', 'an Android phone'), ('real', 'the Android emulator'), ('win', 'Windows'), ('mac', 'Mac'), ('chrome', 'Chrome')) if p.startswith(start)), 'another source')
def ground(p):
    im = Image.open(f'{data}/{p}').convert('RGB'); w, h = im.size; px = im.load()
    rim = [px[x, y] for x in range(w) for y in (0, h - 1)] + [px[x, y] for y in range(h) for x in (0, w - 1)]
    r, g, b = collections.Counter((r // 16, g // 16, b // 16) for r, g, b in rim).most_common(1)[0][0]
    hue, sat, val = colorsys.rgb_to_hsv(r / 15, g / 15, b / 15)
    if val < 0.35: return 'dark'
    if sat < 0.15: return 'white or grey'
    return 'green' if 0.2 <= hue < 0.45 else 'blue' if 0.45 <= hue < 0.75 else 'red, yellow or brown'
slices = collections.defaultdict(list)
for p, s, t in real.values():
    if any(emoji(c) and c != SIGN for c in t): slices['an emoji'].append((p, s, t))
    if SIGN in t: slices["one of LINE's own emoji"].append((p, s, t))
    if any(0x3105 <= ord(c) <= 0x312F or c in 'ˊˇˋ˙ˉ' for c in t): slices['Bopomofo'].append((p, s, t))
    if URL.search(t): slices['an address'].append((p, s, t))
    if len(t) >= 26: slices['26 characters or more'].append((p, s, t))
    if len(t) <= 2: slices['1 or 2 characters'].append((p, s, t))
    slices['on ' + PLATFORM(p)].append((p, s, t)); slices['ground ' + ground(p)].append((p, s, t))
print('the exam by kind (real held-back lines):')
for name in sorted(slices, key=lambda n: (n.startswith('ground'), n.startswith('on '), n)): row(name, slices[name])
