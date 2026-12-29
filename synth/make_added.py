# Draws lines for the characters added to the dictionary that are no emoji (train/added_signs.txt):
# Bopomofo the way it is written in chats in Taiwan, the parts of faces drawn with letters, the
# letters of mathematics used as a fancy alphabet, and the rest, each in a place where it could
# stand. Every character is the one a line is made for the same number of times.
#   make_added.py <folder> <lines for each character>
# IM_SIGNS   the file of added characters (default ../train/added_signs.txt)
# IM_DICT    a dictionary, a character to a line: nothing outside it and IM_SIGNS is drawn
# IM_FONTS   the folder with Roboto-Regular.ttf and NotoSansCJK-Regular.ttc (Android's)
# IM_CJK, IM_LATIN   other fonts in their place, as <file>[:<index>] (PingFang and SF on a Mac)
# IM_MORE    more font files, with commas: a character the two do not hold is drawn with the
#            first that does; a character no font holds gets no lines, and is told
# IM_PICTURES  a folder of small pictures of LINE's own emoji with index.jsonl (collect/
#            line_emoji_pictures.py): then lines for U+FFFC are made instead, <lines> for each
#            picture, the picture pasted in at the height of the text on the ground it was cut from
# Prints numbers only.
import sys, os, json, random, collections
from PIL import Image, ImageDraw, ImageFont
out, each = sys.argv[1], int(sys.argv[2])
random.seed(20261229); os.makedirs(out + '/crops', exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__)); FONTS_DIR = os.environ.get('IM_FONTS', os.path.join(HERE, '..', 'data', 'fonts'))
SIGN = '\ufffc'
ADDED = [l for l in open(os.environ.get('IM_SIGNS', os.path.join(HERE, '..', 'train', 'added_signs.txt')), encoding='utf-8').read().split('\n') if l]
KNOWN = None
if os.environ.get('IM_DICT'): KNOWN = set(open(os.environ['IM_DICT'], encoding='utf-8').read().split('\n')) | set(ADDED) | {' '}
ok = lambda s: ''.join(c for c in s if KNOWN is None or c in KNOWN)

def spec(s, size=40):
    path, _, index = s.rpartition(':') if s.rsplit(':', 1)[-1].isdigit() else (s, '', '0')
    return path, int(index)
LATIN = spec(os.environ.get('IM_LATIN') or f'{FONTS_DIR}/Roboto-Regular.ttf')
CJKS = [spec(os.environ['IM_CJK'])] if os.environ.get('IM_CJK') else [(f'{FONTS_DIR}/NotoSansCJK-Regular.ttc', i) for i in (3, 3, 3, 3, 2, 2, 0)]
MORE = [spec(p) for p in os.environ.get('IM_MORE', '').split(',') if p]
FONTS = {}
def font(which, size):
    if (which, size) not in FONTS: FONTS[(which, size)] = ImageFont.truetype(which[0], size, index=which[1])
    return FONTS[(which, size)]
HOLDS = {}
def holds(which, c):
    # a font that does not hold a character draws its own sign for "missing" (or nothing)
    if (which, c) not in HOLDS:
        f = font(which, 40); m = f.getmask(c)
        HOLDS[(which, c)] = bool(m.getbbox()) and bytes(m) != bytes(f.getmask('\U000F0000')) and bytes(m) != bytes(f.getmask('\uFFFF'))
    return HOLDS[(which, c)]
def font_of(c, cjk):
    if c == ' ': return LATIN
    for which in ([LATIN, cjk] if ord(c) < 0x2E80 and c != '…' else [cjk, LATIN]) + MORE:
        if holds(which, c): return which
    return None

HAN = []
for hi in range(0xA4, 0xC7):
    for lo in list(range(0x40, 0x7F)) + list(range(0xA1, 0xFF)):
        try:
            c = bytes([hi, lo]).decode('big5')
            if '\u4e00' <= c <= '\u9fff' and (KNOWN is None or c in KNOWN): HAN.append(c)
        except Exception: pass
WORDS = [w.strip() for w in open('/usr/share/dict/words') if w.strip().isascii() and w.strip().isalpha() and 2 <= len(w.strip()) <= 10]
PUNCT = list(ok('，。！？、～…')) + ['', '', '', '', '']
def han(a, b): return ''.join(random.choice(HAN[:3000] if random.random() < 0.8 else HAN) for _ in range(random.randint(a, b)))
def english(a, b): return ' '.join(random.choice(WORDS).lower() for _ in range(random.randint(a, b)))
def around(core, most=8):
    # the thing a line is made for, in a sentence
    r = random.random()
    if r < 0.2: return core
    if r < 0.6: return han(1, most) + core + random.choice(PUNCT)
    if r < 0.8: return han(1, most) + core + han(1, most) + random.choice(PUNCT)
    if r < 0.9: return core + han(1, most)
    return english(1, 3) + ' ' + core

# Bopomofo: what begins a syllable, the three in the middle, what ends one; the tones are
# written after it (the light one, ˙, before or after)
FIRST = [chr(o) for o in range(0x3105, 0x311A)]; MIDDLE = list('ㄧㄨㄩ'); LAST = [chr(o) for o in range(0x311A, 0x3127)]
BOPOMOFO = FIRST + LAST + MIDDLE; TONES = list('ˊˇˋ˙ˉ')
def syllable(must=None):
    while True:
        s = (random.choice(FIRST) if random.random() < 0.8 else '') + (random.choice(MIDDLE) if random.random() < 0.35 else '') + (random.choice(LAST) if random.random() < 0.6 else '')
        if must in BOPOMOFO:
            if must in FIRST: s = must + s.lstrip(''.join(FIRST))
            elif must in MIDDLE: s = ''.join(c for c in s if c in FIRST) + must + ''.join(c for c in s if c in LAST)
            else: s = s.rstrip(''.join(LAST)) + must
        if s: break
    tone = must if must in TONES else random.choice(['', '', 'ˊ', 'ˇ', 'ˋ', 'ˋ', '˙'])
    return tone + s if tone == '˙' and random.random() < 0.3 else s + tone
def bopomofo(c):
    r = random.random()
    if c in TONES or r < 0.35:      # syllables spelled out, alone or among characters
        k = random.choice([1, 1, 2, 2, 3, 4]); at = random.randrange(k)
        core = ''.join(syllable(c if i == at else None) for i in range(k))
        return around(core, 6)
    if r < 0.70:                    # one letter in place of a character: 好ㄉ, 是ㄇ, 對ㄚ
        return han(1, 8) + c + random.choice(PUNCT + ['', han(1, 5), han(1, 5)])
    if r < 0.88:                    # the same letter over and over: ㄏㄏㄏ, ㄎㄎ
        return around(c * random.choice([2, 2, 3, 3, 4, 5]), 5)
    return around(''.join([c] + [random.choice(BOPOMOFO) for _ in range(random.randint(1, 4))]), 4)   # a few letters in a row: ㄅㄆㄇ

FACE = list(ok('・ω´`°▽∀≧≦￣︶><^_-.oO*~╯□︵•ㅂ'))
OPEN = {'［': '］', '︻': '', '𐔌': '𐦯', '໒': '꒱'}
BOLD = [chr(o) for o in (0x1D418, 0x1D41E, 0x1D425, 0x1D428, 0x1D430)]
DOUBLE = ['ℂ'] + [chr(o) for o in (0x1D544, 0x1D552, 0x1D556, 0x1D559, 0x1D55A, 0x1D55E, 0x1D563, 0x1D564, 0x1D565, 0x1D56A)]
def face(c):
    mid = ''.join(random.choice(FACE) for _ in range(random.randint(1, 3))) if FACE else ''
    r = random.random()
    if r < 0.4: body = c + mid + c                    # on both sides: ＾_＾, ฅ•ω•ฅ
    elif r < 0.7: body = random.choice(FACE or ['']) + c + random.choice(FACE or [''])   # in the middle: ´д`
    else: body = random.choice([c + mid, mid + c])
    return random.choice(['(%s)', '(%s)', '%s', '（%s）' if KNOWN is None or '（' in KNOWN else '(%s)']) % body
def other(c):
    if c in BOLD or c in DOUBLE:      # a fancy alphabet: a word or two in it
        pool = [x for x in (BOLD if c in BOLD else DOUBLE) if x in ADDED]
        letters = [c] + [random.choice(pool) for _ in range(random.randint(1, 7))]; random.shuffle(letters)
        if len(letters) > 4 and random.random() < 0.4: letters.insert(random.randint(2, len(letters) - 2), ' ')
        return around(''.join(letters), 5) if random.random() < 0.5 else ''.join(letters)
    if '\u4e00' <= c <= '\u9fff':     # a rare character among common ones
        return han(0, 6) + c + han(0, 6) + random.choice(PUNCT) or c
    if c in 'ㅁㅋ': return around(c * random.choice([1, 2, 2, 3, 4, 5]), 5)
    if c in '⋯‼｡': return (han(1, 10) if random.random() < 0.8 else english(1, 4)) + c * random.choice([1, 1, 1, 2]) + random.choice(['', '', han(1, 6)])
    if c in '［］': return random.choice(['［%s］%s', '%s［%s］', '［%s］']).replace('%s', '{}').format(han(1, 5), han(1, 8))
    if c == '︱': return han(1, 5) + c + han(1, 5)
    if c in '︻╦╤':                   # things drawn with the signs of frames
        drawn = random.choice(['︻╦╤─', '︻╤─', '╦╤─', '︻╦─', '╤═', '╦═╤']); drawn = ok(drawn)
        if c not in drawn: drawn = c + drawn
        return around(drawn, 5)
    return around(face(c), 5)

LOOKS = [((255, 255, 255), (17, 17, 17))] * 5 + [((157, 230, 147), (0, 0, 0))] * 3 + [((38, 39, 43), (255, 255, 255)), ((60, 126, 68), (255, 255, 255))]
def paper():
    bg = tuple(random.randint(20, 235) for _ in range(3))
    return bg, ((255, 255, 255) if sum(bg) < 400 else (17, 17, 17))
MARGIN = 6
def draw(text, pictures=(), look=None):
    """The line as a picture, or None where a font is missing for it."""
    size = random.choice([18, 20, 22, 24, 26, 28, 30, 33, 37, 41, 41, 41, 47, 53]); cjk = random.choice(CJKS)
    bg, fg = look or (random.choice(LOOKS) if random.random() < 0.8 else paper())
    parts = []; pictures = list(pictures)
    for c in text:
        if c == SIGN:
            p = pictures.pop(0); side = round(size * random.uniform(1.15, 1.3))
            parts.append(('picture', p.resize((max(1, round(p.width * side / p.height)), side), Image.LANCZOS))); continue
        which = font_of(c, cjk)
        if which is None: return None
        if parts and parts[-1][0] == which: parts[-1] = (which, parts[-1][1] + c)
        else: parts.append((which, c))
    w = sum(t.width + round(size * 0.08) if which == 'picture' else font(which, size).getlength(t) for which, t in parts)
    step = round(size * random.uniform(1.28, 1.40))
    im = Image.new('RGB', (max(1, round(w)) + 2 * MARGIN, step + 2 * MARGIN), bg); dr = ImageDraw.Draw(im)
    x = MARGIN; base = MARGIN + round(step * 0.74)
    for which, t in parts:
        if which == 'picture':
            im.paste(t, (round(x + size * 0.04), round(base - size * 0.88 - (t.height - size) / 2))); x += t.width + round(size * 0.08); continue
        f = font(which, size); dr.text((x, base), t, font=f, fill=fg, anchor='ls'); x += f.getlength(t)
    return im

index = open(out + '/data.jsonl', 'w', encoding='utf-8'); seen = collections.Counter(); n = 0; none = []
def keep(text, im):
    global n
    name = f'{n:06d}.png'; n += 1; im.save(f'{out}/crops/{name}'); seen.update(text)
    index.write(json.dumps({'file': name, 'kind': 'message_line', 'text': text, 'chat': 'synth', 'pass': 'synth', 'width': im.width, 'height': im.height, 'lines': 1}, ensure_ascii=False) + '\n')
if os.environ.get('IM_PICTURES'):
    folder = os.environ['IM_PICTURES']; rows = [json.loads(l) for l in open(folder + '/index.jsonl')]
    for r in rows:
        p = Image.open(f"{folder}/{r['file']}").convert('RGB'); bg = tuple(r['ground']); look = (bg, (255, 255, 255) if sum(bg) < 400 else (17, 17, 17))
        for _ in range(each):
            k = random.choice([1, 1, 1, 1, 2, 3]); t = random.choice([lambda: han(1, 10), lambda: han(1, 10), lambda: english(1, 4), lambda: han(1, 5) + random.choice(PUNCT) + han(1, 5), lambda: ''])()
            others = [p] + [Image.open(f"{folder}/{o['file']}").convert('RGB') for o in random.sample([o for o in rows if o['ground'] == r['ground']], k - 1) if k > 1 and random.random() < 0.5]
            others += [p] * (k - len(others)); r_ = random.random()
            if r_ < 0.65 or not t: text = t + SIGN * k
            elif r_ < 0.8: text = SIGN * k + t
            else: at = random.randint(1, max(1, len(t) - 1)); text = t[:at] + SIGN * k + t[at:]
            im = draw(text.strip(), others, look)
            if im: keep(text.strip(), im)
    print('pictures', len(rows), 'lines', n, 'times the sign is in them', seen[SIGN])
else:
    emoji = lambda c: ord(c) >= 0x1F000 and not 0x1D400 <= ord(c) <= 0x1D7FF
    for c in ADDED:
        if c == SIGN or emoji(c): continue
        if not any(font_of(c, cjk) for cjk in CJKS): none.append(c); continue
        made = 0; tries = 0
        while made < each and tries < each * 4:
            tries += 1; text = (bopomofo(c) if c in BOPOMOFO or c in TONES else other(c)).strip()
            if c not in text or len(text) > 38: continue
            im = draw(text)
            if im: keep(text, im); made += 1
    counts = sorted(seen[c] for c in ADDED if c != SIGN and not emoji(c) and c not in none)
    print('lines', n, 'characters with lines', len(counts), 'each is seen at least', counts[0] if counts else 0, 'at most', counts[-1] if counts else 0)
    print('no font holds', ' '.join(f'U+{ord(c):04X}' for c in none) or 'none')
