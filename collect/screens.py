# Makes pairs of (a piece of a screenshot, what it says) from screens of LINE for Android that
# were kept earlier: a picture and, next to it under the same name, what the app told of its
# screen then (`uiautomator dump`). The same pieces collect/android_tree.py cuts while it reads
# the phone, for screens that are no longer on it.
#   screens.py <out folder> <tag of this pass> <pictures: a pattern in quotes> [more patterns]
#   (run in the image of the service, PPOCR_REC_DIR naming the model that reads)
# A picture and its tree were taken one after the other, and a list still moving in between
# leaves the tree telling of places the picture does not show. android_tree.py takes a second
# picture to tell; here a model reads the pieces that are one line for certain (times, names,
# days, short messages), and a screen is kept only where most of them say what the tree says.
# Then every piece of that screen is kept, also those of emoji alone, which no reading could
# confirm; a single piece that reads as something else altogether is covered or has changed and
# is left out. Messages of several lines go on to collect/cut_lines.py as they are.
# Prints numbers only.
import sys, os, re, html, json, glob, hashlib, collections, difflib, unicodedata
import numpy
sys.path.insert(0, '/srv'); import server
from PIL import Image
out, tag = sys.argv[1], sys.argv[2]; os.makedirs(out + '/crops', exist_ok=True)
MARGIN = 6
KINDS = {'chat_ui_message_text': 'message', 'chat_ui_row_timestamp': 'time', 'chat_ui_row_sender': 'sender',
         'chat_ui_date_indicator_text': 'day', 'chat_ui_row_system_msg_text': 'notice', 'chat_ui_row_system_msg_date': 'notice_time',
         'chat_ui_row_read_count': 'read', 'header_title_count': 'count'}
PER_TEXT = {'message': 2, 'notice': 2, 'sender': 3, 'time': 2, 'day': 2, 'notice_time': 1, 'read': 2, 'count': 2}
ONE_LINE = {'time', 'sender', 'day', 'notice_time', 'count', 'read'}

def tree(xml):
    """Every thing on the screen in the order of the tree: (depth, id, text, bounds)."""
    depth = 0; res = []
    for m in re.finditer(r'<(/?)node\b([^>]*?)(/?)>', xml):
        if m.group(1): depth -= 1; continue
        a = dict(re.findall(r'([\w:-]+)="([^"]*)"', m.group(2)))
        res.append((depth, a.get('resource-id', '').split('/')[-1], html.unescape(a.get('text', '')),
                    list(map(int, re.findall(r'-?\d+', a.get('bounds', '0 0 0 0'))))))
        if not m.group(3): depth += 1
    return res

def covers(all_):
    # What lies over the list of messages (an advertisement, the bar of a new message): the
    # things with a name that come after the list in the tree, overlap it and are smaller.
    i = next((k for k, n in enumerate(all_) if n[1] == 'chathistory_message_list'), None)
    if i is None: return []
    L = all_[i][3]; end = next((k for k in range(i + 1, len(all_)) if all_[k][0] <= all_[i][0]), len(all_))
    return [b for _, rid, _, b in all_[end:] if rid and b != L and b[2] > b[0] and b[3] > b[1] and b[1] < L[3] and b[3] > L[1]]

def emoji(c):
    o = ord(c)
    return o >= 0x1F000 or 0x2600 <= o <= 0x27BF or 0x2300 <= o <= 0x23FF or 0x2B00 <= o <= 0x2BFF or 0xE000 <= o <= 0xF8FF
# what a reading is laid against: the letters, without spaces, emoji and what joins or tints them
plain = lambda s: ''.join(c for c in s if not c.isspace() and not emoji(c) and unicodedata.category(c) not in ('Mn', 'Cf', 'Sk', 'Me'))

def read(pieces):
    with server.TURN:
        return [o['rec_text'] for o in server.LINE.predict(input=[numpy.asarray(p)[:, :, ::-1].copy() for p in pieces], batch_size=16)] if pieces else []

have = collections.Counter(); count = collections.Counter()
if os.path.exists(out + '/data.jsonl'):
    for line in open(out + '/data.jsonl', encoding='utf-8'):
        d = json.loads(line); have[(d['pass'], d['kind'], d['text'])] += 1
index = open(out + '/data.jsonl', 'a', encoding='utf-8')
pictures = sorted(p for pattern in sys.argv[3:] for p in glob.glob(pattern))
# how high one line of a message is: the commonest height of the short ones, over all screens
short = collections.Counter()
for path in pictures:
    x = os.path.splitext(path)[0] + '.xml'
    if not os.path.exists(x): continue
    for _, rid, text, b in tree(open(x, encoding='utf-8').read()):
        if rid == 'chat_ui_message_text' and 0 < len(text) <= 6 and '\n' not in text: short[b[3] - b[1]] += 1
one = short.most_common(1)[0][0] if short else 60
for path in pictures:
    x = os.path.splitext(path)[0] + '.xml'
    if not os.path.exists(x): count['pictures without a tree'] += 1; continue
    all_ = tree(open(x, encoding='utf-8').read()); count['screens'] += 1
    ml = [n for n in all_ if n[1] == 'chathistory_message_list']
    title = next((n[2] for n in all_ if n[1] == 'header_title' and n[2]), None)
    if not ml or not title: count['screens that are no chat'] += 1; continue
    # as android_tree.py marks a chat: by its title, so that a chat read both ways is one chat
    chat = hashlib.md5(title.encode()).hexdigest()[:8]
    im = Image.open(path).convert('RGB'); lt, lb = ml[0][3][1], ml[0][3][3]; over = covers(all_)
    found = []
    for _, rid, text, b in all_:
        kind = KINDS.get(rid)
        if not kind or not text.strip(): continue
        inside = b[1] >= lt + 2 and b[3] <= lb - 2 if kind != 'count' else True
        if not inside or b[2] - b[0] < 8 or b[3] - b[1] < 8: continue
        box = (max(0, b[0] - MARGIN), max(0, b[1] - MARGIN), min(im.width, b[2] + MARGIN), min(im.height, b[3] + MARGIN))
        if any(box[0] < c[2] and box[2] > c[0] and box[1] < c[3] and box[3] > c[1] for c in over): count['(covered, left out)'] += 1; continue
        piece = im.crop(box)
        if len(piece.getcolors(1 << 20) or [0, 0]) < 2: count['(blank, left out)'] += 1; continue
        certain = '\n' not in text and (kind in ONE_LINE or (kind == 'message' and b[3] - b[1] <= one * 1.25)) and len(plain(text)) >= 2
        found.append((kind, text, b, box, piece, certain))
    told = [f for f in found if f[5]]; reads = dict(zip((id(f) for f in told), read([f[4] for f in told])))
    close = {k: difflib.SequenceMatcher(None, plain(f[1]), plain(reads[id(f)]), autojunk=False).ratio() for k, f in enumerate(found) if f[5]}
    if len(close) < 3: count['screens with too little to tell by, left out'] += 1; continue
    if sum(v >= 0.6 for v in close.values()) < 0.7 * len(close): count['screens whose picture does not show what the tree says, left out'] += 1; continue
    count['screens kept'] += 1
    for k, (kind, text, b, box, piece, certain) in enumerate(found):
        if certain and close[k] < 0.3: count['(reads as something else, left out)'] += 1; continue
        key = (tag, kind, text)
        if have[key] >= PER_TEXT[kind]: count['(said often enough already, left out)'] += 1; continue
        have[key] += 1; count[f'pieces: {kind}'] += 1; count['pieces'] += 1
        count['pieces with an emoji'] += any(emoji(c) for c in text)
        name = hashlib.md5(f'{tag}|{chat}|{kind}|{text}|{b}'.encode()).hexdigest()[:16] + '.png'
        piece.save(f'{out}/crops/{name}')
        index.write(json.dumps({'file': name, 'kind': kind, 'text': text, 'chat': chat, 'pass': tag,
                                'width': box[2] - box[0], 'height': box[3] - box[1], 'at': box}, ensure_ascii=False) + '\n')
index.close()
for k, v in count.items(): print(f'{v:7d}  {k}')
