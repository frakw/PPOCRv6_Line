# Makes rows.jsonl and rows/ (what collect/align_rows.py takes) from screens of LINE for Windows
# that were kept earlier: a picture of LINE's window and, next to it under the same name, a
# .json with what Windows' UI Automation told of the window then:
#   {"window": [x, y, width, height], "message_list": [x, y, width, height], "title": "...",
#    "root": {"role", "class", "label", "frame": [x, y, width, height], "children": [...]}}
# LINE for Windows tells of each message as one row with one sentence (who, what, when), so a
# row is a picture of several lines with the text of all of them; align_rows.py finds the lines.
#   window_rows.py <out folder> <pictures: a pattern in quotes> [more patterns]
# Only rows wholly inside the list are taken, and a row seen on several screens once.
# Prints numbers only.
import sys, os, json, glob, hashlib, collections
from PIL import Image
out = sys.argv[1]; os.makedirs(out + '/rows', exist_ok=True)
count = collections.Counter(); seen = set()
def leaves(x):
    if not x.get('children'): yield x
    for child in x.get('children', []): yield from leaves(child)
with open(out + '/rows.jsonl', 'w', encoding='utf-8') as index:
    for path in sorted(p for pattern in sys.argv[2:] for p in glob.glob(pattern)):
        told = os.path.splitext(path)[0] + '.json'
        if not os.path.exists(told): count['pictures without what was told'] += 1; continue
        d = json.load(open(told, encoding='utf-8')); im = Image.open(path).convert('RGB'); count['screens'] += 1
        wx, wy = d['window'][0], d['window'][1]; lx, ly, lw, lh = d['message_list']
        chat = hashlib.md5(d.get('title', '').encode()).hexdigest()[:16]
        for x in leaves(d['root']):
            label = (x.get('label') or '').strip(); fx, fy, fw, fh = x['frame']
            if not label or x.get('role') != 'Text': continue
            if fy < ly or fy + fh > ly + lh or fx < lx - 1 or fx + fw > lx + lw + 1 or fh < 8: continue
            key = (chat, label, round(fh))
            if key in seen: count['rows seen before'] += 1; continue
            seen.add(key); count['rows'] += 1
            box = [round(fx - wx), round(fy - wy), round(fx - wx + fw), round(fy - wy + fh)]
            name = hashlib.md5(f'{chat}|{label}|{box}'.encode()).hexdigest()[:16] + '.png'
            im.crop(box).save(f'{out}/rows/{name}')
            index.write(json.dumps({'chat': chat, 'file': name, 'width': box[2] - box[0], 'height': box[3] - box[1],
                                    'parts': [{'role': 'Text', 'label': label, 'value': '', 'x': 0.0, 'y': 0.0, 'width': fw, 'height': fh}]}, ensure_ascii=False) + '\n')
print('chats', len({k[0] for k in seen}))
for k, v in count.items(): print(f'{v:7d}  {k}')
