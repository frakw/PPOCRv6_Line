# Draws pairs of (a piece of a chat screen, what it says) with the fonts of Android, in the
# looks measured on real pieces: for training a reader of text on more words than a few
# chats hold. The words are made up; phrases of the real pieces are mixed in when given.
#   make.py <folder> <how many> [folder of real pairs to take phrases from] [file of chats not to take from]
# IM_HARD=1 draws addresses, codes and words of letters that look alike instead of sentences;
# IM_EMOJI=<file of emoji> adds emoji to the sentences, drawn with NotoColorEmojiLegacy.ttf
# (Android's, to be put with the other fonts).
import sys, os, json, random, hashlib
from PIL import Image, ImageDraw, ImageFont
out, count = sys.argv[1], int(sys.argv[2]); real = sys.argv[3] if len(sys.argv) > 3 else None
# chats held back for judging: no phrase of theirs may be drawn into what is trained on
HELD = set(open(sys.argv[4]).read().split()) if len(sys.argv) > 4 else set()
random.seed(20261227); os.makedirs(out + '/crops', exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__)); FONTS_DIR = os.environ.get('IM_FONTS', os.path.join(HERE, '..', 'data', 'fonts'))
MARGIN = 6
# The common characters of Traditional Chinese: the first level of Big5.
HAN = []
for hi in range(0xA4, 0xC7):
    for lo in list(range(0x40, 0x7F)) + list(range(0xA1, 0xFF)):
        try:
            c = bytes([hi, lo]).decode('big5')
            if '\u4e00' <= c <= '\u9fff': HAN.append(c)
        except Exception: pass
WORDS = [w.strip() for w in open('/usr/share/dict/words') if w.strip().isascii() and w.strip().isalpha() and 2 <= len(w.strip()) <= 10]
PUNCT = list('，。！？、～…：；') + ['', '', '', '']
PHRASES = []
if real:
    for line in open(real + '/data.jsonl'):
        d = json.loads(line)
        if d['kind'] in ('message', 'notice') and d['chat'] not in HELD:
            for part in d['text'].replace('\n', ' ').split():
                if 2 <= len(part) <= 24: PHRASES.append(part)
# Words a reader gets wrong without seeing many: addresses and codes of letters that look alike
# (I l 1, O 0 o), and emoji (drawn with Android's own, IM_EMOJI names the characters to use).
HARD = bool(os.environ.get('IM_HARD'))
EMOJI_FONT = None; EMOJI = []
if os.environ.get('IM_EMOJI'):
    EMOJI_FONT = ImageFont.truetype(f'{FONTS_DIR}/NotoColorEmojiLegacy.ttf', 109)
    EMOJI = [c for c in open(os.environ['IM_EMOJI'], encoding='utf-8').read() if not c.isspace() and EMOJI_FONT.getmask(c).getbbox()]
EMOJIS = set(EMOJI)
ALIKE = 'IlO0o1'
def token(n=None):
    n = n or random.choice([4, 6, 6, 8, 8, 10, 11, 11, 12, 16, 20, 24])
    pool = random.choice(['abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789' + ALIKE * 5] * 5 + ['abcdefghijklmnopqrstuvwxyz0123456789' + 'lo01' * 3, 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789' + 'IO01' * 4, '0123456789abcdef', 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_' + ALIKE * 4])
    return ''.join(random.choice(pool) for _ in range(n))
def word(): return random.choice(WORDS).lower()
def link():
    host = random.choice([lambda: f'{word()}.{random.choice(["com", "tw", "org", "io", "net", "me", "co", "com.tw", "gov.tw", "edu.tw"])}', lambda: f'www.{word()}.com', lambda: random.choice(['youtu.be', 'bit.ly', 'reurl.cc', 'lin.ee', 'line.me', 'goo.gl', 'maps.app.goo.gl', 'forms.gle', 'drive.google.com', 'docs.google.com', 'github.com', 'www.youtube.com', 'www.instagram.com', 'www.facebook.com', 'meet.google.com', 'shopee.tw', 't.co', 'tinyurl.com', 'open.spotify.com'])])()
    path = '/'.join(random.choice([token, word, word, lambda: str(random.randint(1, 999999)), lambda: word() + '-' + word(), lambda: word().capitalize() + word().capitalize()])() for _ in range(random.choice([1, 1, 2, 2, 3, 4])))
    query = ('?' + '&'.join(f'{random.choice([word(), "id", "v", "si", "utm_source", "usp", "t", "p", "ref", "igsh", "fbclid", "list"])}={random.choice([token, word, lambda: str(random.randint(0, 99999))])()}' for _ in range(random.choice([1, 1, 2, 3])))) if random.random() < 0.4 else ''
    return random.choice(['https://', 'https://', 'https://', 'http://', '']) + host + '/' + path + query
IWORDS = ['I', 'I', 'I', "I'm", "I'll", "I've", "I'd", 'It', 'Is', 'In', 'If', 'ID', 'IP', 'OK', 'Ok', 'OK', 'ok', 'Oh', 'On', 'Of', 'Or', 'Off', 'Our', 'Out', 'Old', 'One', 'Only', 'Open', 'Ill', 'Illinois', 'Iris', 'Ian', 'Ivy', 'Ida', 'Italy', 'India', 'Island', 'Inc', 'Intel', 'IKEA', 'IG', 'IOS', 'iOS', 'AI', 'LINE', 'Line', 'LOL', 'lol', 'all', 'will', 'tell', 'call', 'still', 'little', 'hello', 'Hello', 'OIL', 'oil', 'Lily', 'Bill', 'Will', 'Illustrator', 'WiFi', 'Wi-Fi', 'PDF', 'URL', 'QR', 'NO', 'No', 'TO', 'DO', 'GO', 'SO', 'Olivia', 'Oliver', 'Oscar', 'Otto', 'Owl', 'OMG', 'O', 'l', 'II', 'III', 'IV', 'VI', 'XL', 'LLC', 'LCD', 'LED', '0', '1', '10', '100', '1000', '101', '2026', '00', 'O2', 'CO2', 'H2O', 'A1', 'B1', 'l0', 'I0', 'O1']
def hard():
    r = random.random()
    if r < 0.38: return link()
    if r < 0.52: return han(random.randint(1, 8)) + random.choice(['', '：', ' ', '\n', '\n', '，']) + link()
    if r < 0.60: return link() + random.choice([' ', '\n']) + han(random.randint(1, 8))
    if r < 0.70: return random.choice(['', han(random.randint(1, 5)) + random.choice(['：', ':', ' ', '']), 'ID: ', 'id ', 'PW:', 'Wi-Fi ', 'code ', 'No.']) + token()
    if r < 0.76: return f'{word()}{random.choice(["", ".", "_"])}{random.choice([word(), token(4), str(random.randint(1, 9999))])}@{random.choice(["gmail.com", "yahoo.com.tw", "hotmail.com", "outlook.com", "icloud.com", word() + ".edu.tw", word() + ".com"])}'
    if r < 0.93: return ' '.join(random.choice(IWORDS) if random.random() < 0.45 else random.choice(WORDS) for _ in range(random.randint(1, 9))) + random.choice(PUNCT[:0] + ['', '', '.', '!', '?', ','])
    return han(random.randint(1, 6)) + ' ' + ' '.join(random.choice(IWORDS) for _ in range(random.randint(1, 3))) + ' ' + han(random.randint(0, 6))
def with_emoji(text):
    k = random.choice([1, 1, 1, 1, 2, 2, 3, 4]); e = random.choice(EMOJI)
    marks = ''.join(e if random.random() < 0.7 else random.choice(EMOJI) for _ in range(k))
    r = random.random()
    if r < 0.12: return marks
    if r < 0.75: return text + marks
    if r < 0.85: return marks + text
    at = random.randint(1, max(1, len(text) - 1)); return text[:at] + marks + text[at:]
def han(n): return ''.join(random.choice(HAN[:3000] if random.random() < 0.8 else HAN) for _ in range(n))
def english(n): return ' '.join(random.choice(WORDS) if random.random() < 0.9 else random.choice(WORDS).capitalize() for _ in range(n))
def number():
    return random.choice([lambda: str(random.randint(0, 99999)), lambda: f'{random.randint(1, 12)}/{random.randint(1, 28)}',
        lambda: f'{random.randint(0, 23)}:{random.randint(0, 59):02d}', lambda: f'${random.randint(1, 9999):,}',
        lambda: f'09{random.randint(10000000, 99999999)}', lambda: f'{random.randint(1, 100)}%',
        lambda: f'https://{random.choice(WORDS).lower()}.{random.choice(["com", "tw", "org", "io"])}/{random.choice(WORDS).lower()}{random.randint(1, 999)}'])()
def spaced():
    # Chinese written with spaces between its words, as people do in chats: the stock model
    # leaves such spaces out.
    parts = []
    for _ in range(random.choice([2, 2, 3, 3, 4, 5])):
        r = random.random()
        parts.append(han(random.randint(1, 6)) if r < 0.78 else random.choice(WORDS) if r < 0.9 else number())
    gap = random.choice([' ', ' ', ' ', '  ', '\u3000'])
    return gap.join(parts)
def sentence():
    if HARD and random.random() < 0.92: return hard().strip()
    if EMOJI and random.random() < 0.92: return with_emoji(plain_sentence())
    return plain_sentence()
def plain_sentence():
    if os.environ.get('IM_SPACES') and random.random() < 0.85: return spaced()
    kind = random.random(); parts = []
    for _ in range(random.choice([1, 1, 1, 2, 2, 3, 4, 6])):
        r = random.random()
        if kind < 0.45: p = han(random.randint(1, 12))
        elif kind < 0.6: p = english(random.randint(1, 7))
        else: p = han(random.randint(1, 8)) if r < 0.5 else english(random.randint(1, 3)) if r < 0.75 else number()
        if PHRASES and random.random() < 0.25: p = random.choice(PHRASES)
        parts.append(p + random.choice(PUNCT))
    text = ''.join(p if i == 0 or not (p[:1].isascii() and parts[i - 1][-1:].isascii()) else ' ' + p for i, p in enumerate(parts))
    if random.random() < 0.12 and len(text) > 6:
        at = random.randint(2, len(text) - 2); text = text[:at].rstrip() + '\n' + text[at:].lstrip()
    return text.strip()
def clock():
    h, m = random.randint(0, 23), random.randint(0, 59)
    return random.choice([f'{h}:{m:02d}', f'{(h - 1) % 12 + 1}:{m:02d} {"AM" if h < 12 else "PM"}', f'{"上午" if h < 12 else "下午"} {(h - 1) % 12 + 1}:{m:02d}', f'{"上午" if h < 12 else "下午"}{(h - 1) % 12 + 1}:{m:02d}'])
def day():
    mo, d = random.randint(1, 12), random.randint(1, 28)
    return random.choice([f'{random.choice(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])}, {random.choice(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])} {d:02d}',
        f'{mo}/{d}({random.choice("一二三四五六日")})', f'{random.randint(2019, 2027)}/{mo}/{d}({random.choice("一二三四五六日")})', 'Today', 'Yesterday', '今天', '昨天', f'{mo}月{d}日 週{random.choice("一二三四五六日")}'])
def name(): return random.choice([lambda: han(random.randint(2, 4)), lambda: random.choice(WORDS).capitalize(), lambda: han(random.randint(1, 3)) + random.choice(WORDS).capitalize(),
    lambda: random.choice(WORDS).capitalize() + ' ' + random.choice(WORDS).capitalize(), lambda: han(2) + str(random.randint(1, 99))])()
FONTS = {}
def font(which, size):
    if which == 'emoji': return EMOJI_FONT
    if (which, size) not in FONTS:
        FONTS[(which, size)] = ImageFont.truetype(f'{FONTS_DIR}/Roboto-Regular.ttf', size) if which == 'latin' else ImageFont.truetype(f'{FONTS_DIR}/NotoSansCJK-Regular.ttc', size, index=which)
    return FONTS[(which, size)]
def runs(text):
    # stretches of one font: Latin letters and digits in Roboto, the rest in the CJK font
    res = []
    for c in text:
        w = 'emoji' if c in EMOJIS else 'latin' if ord(c) < 0x2E80 and c not in '…' else 'cjk'
        if res and res[-1][0] == w: res[-1][1] += c
        else: res.append([w, c])
    return res
EM = 1.17  # how wide an emoji is, in letter sizes
def width(text, size, cjk): return sum(len(t) * size * EM if w == 'emoji' else font('latin' if w == 'latin' else cjk, size).getlength(t) for w, t in runs(text))
GLYPHS = {}
def emoji_picture(c, size):
    if (c, size) not in GLYPHS:
        im = Image.new('RGBA', (160, 160), (0, 0, 0, 0)); ImageDraw.Draw(im).text((10, 10), c, font=EMOJI_FONT, embedded_color=True)
        box = im.getbbox(); side = round(size * 1.08); GLYPHS[(c, size)] = im.crop(box).resize((side, side), Image.LANCZOS)
    return GLYPHS[(c, size)]
def wrap(text, size, cjk, room):
    lines = []
    for para in text.split('\n'):
        # where a line may break: after any CJK character, before a Latin word
        tokens, word = [], ''
        for c in para:
            if ord(c) >= 0x2E80 or c in EMOJIS: tokens += [word, c] if word else [c]; word = ''
            elif c == ' ': tokens.append(word + ' '); word = ''
            else: word += c
        if word: tokens.append(word)
        line = ''
        for t in tokens:
            if line and width((line + t).rstrip(), size, cjk) > room: lines.append(line.rstrip()); line = ''
            while len(t) > 2 and width(t.rstrip(), size, cjk) > room:  # an address longer than a line breaks anywhere
                k = len(t) - 1
                while k > 1 and width(t[:k], size, cjk) > room: k -= 1
                lines.append(t[:k]); t = t[k:]
            line += t
        lines.append(line.rstrip())
    return lines
LOOKS = {  # (background, letters) as measured, plus chat wallpapers of any colour
    'message': [((255, 255, 255), (17, 17, 17))] * 5 + [((157, 230, 147), (0, 0, 0))] * 3 + [((38, 39, 43), (255, 255, 255)), ((60, 126, 68), (255, 255, 255))],
    'onpaper': None,
}
def paper():
    bg = tuple(random.randint(20, 235) for _ in range(3)); dark = sum(bg) < 400
    fg = (255, 255, 255) if dark or random.random() < 0.6 else random.choice([(17, 17, 17), (70, 85, 108)])
    if abs(sum(fg) - sum(bg)) < 200: fg = (255, 255, 255) if sum(bg) < 380 else (17, 17, 17)
    return bg, fg
def make(kind):
    scale = random.choice([0.9, 1.0, 1.0, 1.0, 1.15, 1.3])
    cjk = random.choice([3, 3, 3, 3, 2, 2, 0])
    if kind == 'message': text, size, room, (bg, fg) = sentence(), round(41 * scale), random.randint(360, 723), random.choice(LOOKS['message'])
    elif kind == 'notice': text, size, room, (bg, fg) = sentence(), round(33 * scale), 860, paper()
    elif kind == 'sender': text, size, room, (bg, fg) = name(), round(33 * scale), 2000, paper()
    elif kind == 'time': text, size, room, (bg, fg) = clock(), round(27 * scale), 2000, paper()
    else: text, size, room, (bg, fg) = day(), round(33 * scale), 2000, paper()
    lines = wrap(text, size, cjk, room)
    step = round(size * random.uniform(1.28, 1.40))
    w = max(1, round(max(width(l, size, cjk) for l in lines))); h = step * len(lines)
    im = Image.new('RGB', (w + 2 * MARGIN, h + 2 * MARGIN), bg); dr = ImageDraw.Draw(im)
    places = []
    for i, line in enumerate(lines):
        x = MARGIN + (0 if kind == 'message' else (w - width(line, size, cjk)) / 2 if len(lines) > 1 else 0)
        base = MARGIN + i * step + round(step * 0.74)
        # where this line is in the picture, with the same margin a piece has
        places.append((line, (max(0, round(x) - MARGIN), i * step, min(w + 2 * MARGIN, round(x + width(line, size, cjk)) + MARGIN), (i + 1) * step + 2 * MARGIN)))
        for wch, t in runs(line):
            if wch == 'emoji':
                for c in t:
                    g = emoji_picture(c, size); im.paste(g, (round(x + size * (EM - 1.08) / 2), round(base - size * 0.93)), g); x += size * EM
                continue
            f = font('latin' if wch == 'latin' else cjk, size)
            dr.text((x, base), t, font=f, fill=fg, anchor='ls'); x += f.getlength(t)
    return text, im, places
index = open(out + '/data.jsonl', 'w'); made = {}
KINDS = ['message'] * 70 + ['notice'] * 8 + ['sender'] * 9 + ['time'] * 7 + ['day'] * 6
for n in range(count):
    kind = random.choice(KINDS); text, im, places = make(kind)
    if not text.strip(): continue
    name_ = f'{n:06d}.png'; im.save(f'{out}/crops/{name_}')
    index.write(json.dumps({'file': name_, 'kind': kind, 'text': text, 'chat': 'synth', 'pass': 'synth', 'width': im.width, 'height': im.height, 'lines': len(places)}, ensure_ascii=False) + '\n')
    # A text of several lines also gives each line for itself: a reader of lines learns from lines.
    if len(places) > 1:
        for i, (line, box) in enumerate(places):
            if not line.strip(): continue
            part = im.crop(box); lname = f'{n:06d}_{i}.png'; part.save(f'{out}/crops/{lname}')
            index.write(json.dumps({'file': lname, 'kind': kind + '_line', 'text': line, 'chat': 'synth', 'pass': 'synth', 'width': part.width, 'height': part.height, 'lines': 1}, ensure_ascii=False) + '\n')
    made[kind] = made.get(kind, 0) + 1
print('made', made, 'characters of Chinese to draw from', len(HAN), 'English words', len(WORDS), 'real phrases mixed in', len(PHRASES))
