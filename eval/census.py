# A census of what a model reads wrong on the real lines held back, read the way the service
# reads (the line in its own shape): every wrong line is put into one kind, by source, by
# length and by what the line holds. For planning what to collect or change next, and to
# measure every later model the same way.
#   census.py <folder of lists> <folder the paths are from> <folder of the model>
#   (run where paddleocr is; the lists are the val_<source>.txt of lists/make_lists.py)
# A line is wrong where what was read is not the label, character for character, spaces too
# (PaddleOCR's own judging leaves spaces out, so its numbers are higher). The kinds, the first
# that fits:
#   outside      the label holds a character the model's dictionary lacks
#   line emoji   one of LINE's own emoji (U+FFFC) is lost, added or misread
#   emoji        an emoji is lost, added or read as another
#   spaces       only spaces differ
#   look-alike   only characters differ that are drawn alike: full and half width, upper and
#                lower case, 0 O o, l I 1 |, twins among punctuation
#   ends         characters lost or added at an end of the line only (the crop)
#   runs         three or more characters in a row lost or added inside the line
#   latin        only Latin letters or digits are wrong, in a line that also holds CJK
#   cjk          only CJK characters are wrong, one for one
#   other
# SHEETS=<folder> also writes pictures there to judge by eye whether the label is at fault: up to
# PER (50) wrong lines of each source, each with its label and what was read. They show text of
# chats: they stay on the machine. FONT names a font to write them with.
# Prints numbers only.
import sys, os, re, glob, random, collections, difflib, unicodedata
import yaml
from paddleocr import TextRecognition
lists, data, model_dir = sys.argv[1:4]
model = TextRecognition(model_name='PP-OCRv6_small_rec', model_dir=model_dir)
KNOWN = set(yaml.safe_load(open(model_dir + '/inference.yml', encoding='utf-8'))['PostProcess']['character_dict']) | {' '}
SIGN = '\ufffc'
def emoji(c):
    o = ord(c)
    return o >= 0x1F000 and not 0x1D400 <= o <= 0x1D7FF or 0x2600 <= o <= 0x27BF or 0x2300 <= o <= 0x23FF or 0x2B00 <= o <= 0x2BFF or o in (0xFE0F, 0x200D, 0x20E3)
cjk = lambda c: 0x2E80 <= ord(c) <= 0x9FFF or 0xAC00 <= ord(c) <= 0xD7AF or 0x3100 <= ord(c) <= 0x312F
latin = lambda c: c.isascii() and c.isalnum()
TWINS = [('0Oo', '0'), ('lI1|｜︱', 'l'), ('。｡.', '.'), ('，,、､', ','), ('「『」』"“”〝〞', '"'), ("'‘’`´ˊˋ", "'"), ('～~〜', '~'), ('-－—–ー一_─ㄧ', '-'), ('…⋯', '…'), ('・·•･˙', '·'), ('ㄇ冂', '冂'), ('ㄈ匚', '匚'), ('ㄒT', 'T')]
TWIN = {c: to for chars, to in TWINS for c in chars}
def fold(s, case=True):
    s = unicodedata.normalize('NFKC', s).replace('...', '…')
    s = ''.join(TWIN.get(c, c) for c in s)      # before the case is folded: I and l are twins, i is not
    return s.lower() if case else s
squash = lambda s: ''.join(s.split())
def kind(label, read):
    if any(c not in KNOWN and unicodedata.category(c) not in ('Mn', 'Me', 'Cf', 'Sk') for c in label): return 'outside'
    ops = [(op, label[a:b], read[x:y], a, b) for op, a, b, x, y in difflib.SequenceMatcher(None, label, read, autojunk=False).get_opcodes() if op != 'equal']
    if any(SIGN in t + r for _, t, r, _, _ in ops): return 'line emoji'
    if any(emoji(c) for _, t, r, _, _ in ops for c in t + r): return 'emoji'
    if squash(label) == squash(read): return 'spaces'
    if fold(squash(label)) == fold(squash(read)): return 'look-alike'
    if all((a <= 1 or b >= len(label) - 1) and op != 'replace' for op, t, r, a, b in ops): return 'ends'
    if any(op != 'replace' and len(t + r) >= 3 for op, t, r, _, _ in ops): return 'runs'
    wrong = ''.join(squash(t + r) for _, t, r, _, _ in ops)
    if wrong and all(latin(c) for c in wrong) and any(cjk(c) for c in label): return 'latin'
    if wrong and all(cjk(c) for c in wrong) and all(op == 'replace' and len(t) == len(r) for op, t, r, _, _ in ops): return 'cjk'
    return 'other'
KINDS = ['outside', 'line emoji', 'emoji', 'spaces', 'look-alike', 'ends', 'runs', 'latin', 'cjk', 'other']
length = lambda t: next(name for most, name in ((2, '1-2'), (10, '3-10'), (25, '11-25'), (10 ** 9, '26+')) if len(t) <= most)
URL = re.compile(r'https?://|www\.|\.[a-z]{2,3}/|\.com\b')
def holds(t): return [name for name, yes in (('an emoji', any(emoji(c) or c == SIGN for c in t)), ('an address', bool(URL.search(t))), ('a number', any(c.isdigit() for c in t))) if yes] or ['none of these']
SHEETS = os.environ.get('SHEETS'); PER = int(os.environ.get('PER', 50)); random.seed(20261229)
by_kind = collections.defaultdict(collections.Counter); by_len = collections.defaultdict(lambda: [0, 0]); by_what = collections.defaultdict(lambda: [0, 0]); scores = []
total = collections.Counter(); wrongs = {}
for path in sorted(glob.glob(lists + '/val_*.txt')):
    source = os.path.basename(path)[4:-4]
    rows = [l.rstrip('\n').partition('\t') for l in open(path, encoding='utf-8')]
    rows = [(p, t) for p, _, t in rows if not p.startswith('synth')]
    if not rows or source in ('list',) or source.startswith('x_'): continue
    bad = []
    for i in range(0, len(rows), 16):
        for (p, t), r in zip(rows[i:i + 16], model.predict(input=[f'{data}/{p}' for p, _ in rows[i:i + 16]], batch_size=16)):
            read, sure = r['rec_text'], float(r['rec_score']); right = read == t
            total[source] += 1; by_len[length(t)][0] += 1; scores.append((sure, right))
            for w in holds(t): by_what[w][0] += 1
            if right: continue
            k = kind(t, read); by_kind[source][k] += 1; by_len[length(t)][1] += 1; bad.append((p, t, read, k))
            for w in holds(t): by_what[w][1] += 1
    wrongs[source] = bad
print('wrong lines by source and kind (lines, wrong, then the kinds in order: ' + ', '.join(KINDS) + ')')
for s in sorted(total):
    n = sum(by_kind[s].values()); print(f"  {s}: {total[s]} lines, {n} wrong ({100 * (1 - n / total[s]):.2f} % right): " + ' '.join(str(by_kind[s][k]) for k in KINDS))
allk = collections.Counter(); [allk.update(c) for c in by_kind.values()]; n = sum(allk.values()); lines = sum(total.values())
print(f"  all: {lines} lines, {n} wrong ({100 * (1 - n / lines):.2f} % right): " + ' '.join(str(allk[k]) for k in KINDS))
print('by length of the label: ' + '; '.join(f"{k} characters {v[0]} lines, {v[1]} wrong ({100 * v[1] / max(1, v[0]):.1f} %)" for k, v in sorted(by_len.items(), key=lambda x: ['1-2', '3-10', '11-25', '26+'].index(x[0]))))
print('by what the label holds: ' + '; '.join(f"{k} {v[0]} lines, {v[1]} wrong ({100 * v[1] / max(1, v[0]):.1f} %)" for k, v in sorted(by_what.items())))
bad = sorted(s for s, right in scores if not right); good = sorted(s for s, right in scores if right)
if bad:
    at = bad[(len(bad) - 1) // 2]; cost = sum(1 for s in good if s <= at)
    print(f"how sure: saying nothing at {at:.4f} or less leaves out {sum(1 for s in bad if s <= at)} of {len(bad)} wrong lines and {cost} of {len(good)} right ones ({100 * cost / max(1, len(good)):.2f} %)")
    for share in (0.25, 0.75, 0.9):
        at = bad[min(len(bad) - 1, int(len(bad) * share))]; cost = sum(1 for s in good if s <= at)
        print(f"          at {at:.4f} or less: {sum(1 for s in bad if s <= at)} wrong lines, {cost} right ones ({100 * cost / max(1, len(good)):.2f} %)")
if SHEETS:
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(SHEETS, exist_ok=True); font = ImageFont.truetype(os.environ.get('FONT', f'{data}/fonts/NotoSansCJK-Regular.ttc'), 22, index=3)
    for s, rows in wrongs.items():
        rows = random.sample(rows, min(PER, len(rows)))
        for page in range(0, len(rows), 10):
            sheet = Image.new('RGB', (1500, 10 * 112), (255, 255, 255)); dr = ImageDraw.Draw(sheet)
            for i, (p, t, read, k) in enumerate(rows[page:page + 10]):
                im = Image.open(f'{data}/{p}').convert('RGB'); im = im.resize((min(1480, max(1, im.width * 44 // im.height)), 44)); y = i * 112
                sheet.paste(im, (10, y + 4)); dr.text((10, y + 50), f'{page + i + 1} {k} | label: {t}', font=font, fill=(0, 90, 0)); dr.text((10, y + 78), f'      read: {read}', font=font, fill=(160, 0, 0))
            sheet.save(f'{SHEETS}/{s}_{page // 10}.png')
    print('sheets written for', len(wrongs), 'sources')
