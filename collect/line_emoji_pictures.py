# Cuts the small pictures of LINE's own emoji out of the pieces whose label names them, for
# synth/make_added.py to paste into drawn lines (IM_PICTURES): the model sees too few real lines
# with U+FFFC to learn the sign from them alone. The pictures are part of somebody's chat screens
# and stay where the pieces are; they are never published.
#   line_emoji_pictures.py <out folder> <folder with data.jsonl, crops/ and line_emoji.txt> [more]
#   (needs opencv; HELD may name a file of chats whose pieces are not cut from, those judged on)
# A picture is taken only where the piece leaves no doubt: its label holds no other emoji, and
# the stretches that stand out from the bubble, are about square and have colour are exactly as
# many as the names collect/line_emoji.py marked `e`. An emoji without colour is not found this
# way. At most PER of one name are kept (default 4). Writes index.jsonl: file, name, the colour
# of the bubble it was cut from. Prints numbers only.
import sys, os, re, json, collections
import numpy as np, cv2
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
HELD = set(open(os.environ['HELD']).read().split()) if os.environ.get('HELD') else set()
PER = int(os.environ.get('PER', 4))
NAMED = re.compile(r'\(([a-z][a-z ]{1,20})\)')
def emoji(c):
    o = ord(c)
    return o >= 0x1F000 or 0x2600 <= o <= 0x27BF or 0x2300 <= o <= 0x23FF or 0x2B00 <= o <= 0x2BFF or 0xE000 <= o <= 0xF8FF
count = collections.Counter(); per = collections.Counter(); n = 0
index = open(out + '/index.jsonl', 'w', encoding='utf-8')
for folder in sys.argv[2:]:
    told = dict(l.rstrip('\n').split('\t') for l in open(folder + '/line_emoji.txt', encoding='utf-8') if '\t' in l)
    for l in open(folder + '/data.jsonl', encoding='utf-8'):
        r = json.loads(l); marks = told.get(r['file'])
        if not marks or 'e' not in marks: continue
        count['pieces with an emoji of LINE'] += 1
        names = [name for name, m in zip(NAMED.findall(r['text']), marks) if m == 'e']
        if r['chat'] in HELD: count['  of a chat judged on, not cut from'] += 1; continue
        if any(emoji(c) for c in r['text']): count['  with another emoji too, not cut from'] += 1; continue
        im = cv2.imread(f"{folder}/crops/{r['file']}")
        if im is None: continue
        colours, numbers = np.unique(im.reshape(-1, 3) // 8, axis=0, return_counts=True)
        ground = colours[numbers.argmax()].astype(int) * 8 + 4
        apart = np.abs(im.astype(int) - ground).max(axis=2) > 40
        hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV).astype(int); strong = (hsv[..., 1] > 60) & (hsv[..., 2] > 70) & apart
        k, labels, stats, _ = cv2.connectedComponentsWithStats(cv2.dilate(apart.astype(np.uint8), np.ones((3, 3), np.uint8)))
        boxes = []
        for i in range(1, k):
            x, y, w, h, area = stats[i]
            if h < 20 or h > 160 or not 0.7 <= w / h <= 1.45: continue
            if strong[y:y + h, x:x + w][labels[y:y + h, x:x + w] == i].mean() < 0.12: continue
            boxes.append((x, y, w, h))
        if len(boxes) != len(names): count['  where the stretches found are not as many as the names'] += 1; continue
        for name, (x, y, w, h) in zip(names, sorted(boxes, key=lambda b: (round(b[1] / max(1, b[3])), b[0]))):
            count['pictures found'] += 1
            if per[name] >= PER: continue
            per[name] += 1; file = f'{n:04d}.png'; n += 1
            cv2.imwrite(f'{out}/{file}', im[max(0, y - 1):y + h + 1, max(0, x - 1):x + w + 1])
            index.write(json.dumps({'file': file, 'name': name, 'ground': [int(v) for v in ground[::-1]]}) + '\n')
for key, v in count.items(): print(f'{v:7d}  {key}')
print(f'{n:7d}  pictures kept, of {len(per)} different emoji')
