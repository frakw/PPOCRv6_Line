# Turns pictures of whole rows with the text of each (as LINE for Windows gives them) into
# single lines with their text: the lines are found by PP-OCR's detector and read by its
# stock model, and what was read is laid against the known text of the row. A line is kept
# only where the reading fits a stretch of the known text closely; its label is then that
# stretch, so the label is right also where the model misread a little.
#   align_rows.py <folder with rows.jsonl and rows/> <out folder>     (needs paddleocr)
# Prints numbers only.
import sys, json, os, difflib, collections
from PIL import Image
from paddleocr import PaddleOCR
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out + '/crops', exist_ok=True)
MODEL = os.environ.get('PPOCR_MODEL', 'PP-OCRv6_small'); MARGIN = 4; CLOSE = float(os.environ.get('IM_CLOSE', '0.8'))
ocr = PaddleOCR(text_detection_model_name=f'{MODEL}_det', text_recognition_model_name=f'{MODEL}_rec', use_doc_orientation_classify=False,
                use_doc_unwarping=False, use_textline_orientation=False, enable_mkldnn=False)
count = collections.Counter(); seen = set()
with open(out + '/data.jsonl', 'w') as index:
    for line in open(src + '/rows.jsonl', encoding='utf-8'):
        row = json.loads(line)
        if row['file'] in seen: continue
        seen.add(row['file'])
        told = '\n'.join((p.get('label') or p.get('value') or '') for p in row['parts'])
        # the known text without spaces, and where each of its characters was
        places = [i for i, c in enumerate(told) if not c.isspace()]; known = ''.join(told[i] for i in places)
        path = f"{src}/rows/{row['file']}"
        if not known or not os.path.exists(path): continue
        count['rows'] += 1
        found = ocr.predict(path)[0]; im = Image.open(path).convert('RGB'); at = 0
        lines = sorted(zip(found['rec_boxes'], found['rec_texts']), key=lambda l: (round((l[0][1] + l[0][3]) / 2 / max((l[0][3] - l[0][1]) / 3, 1)), l[0][0]))
        for n, (box, read) in enumerate(lines):
            read = ''.join(read.split()); count['lines found'] += 1
            if len(read) < 2: count['too short'] += 1; continue
            blocks = [b for b in difflib.SequenceMatcher(None, known, read, autojunk=False).get_matching_blocks() if b.size]
            if not blocks: count['not in the known text'] += 1; continue
            # the stretch of the known text this line is: from where the reading begins to where it ends
            a = max(0, blocks[0].a - blocks[0].b); b = min(len(known), blocks[-1].a + blocks[-1].size + (len(read) - blocks[-1].b - blocks[-1].size))
            if difflib.SequenceMatcher(None, known[a:b], read, autojunk=False).ratio() < CLOSE or abs((b - a) - len(read)) > max(1, len(read) // 5):
                count['not close enough'] += 1; continue
            label = ' '.join(told[places[a]:places[b - 1] + 1].split())
            x0, y0, x1, y1 = [int(v) for v in box]
            piece = im.crop((max(0, x0 - MARGIN), max(0, y0 - MARGIN), min(im.width, x1 + MARGIN), min(im.height, y1 + MARGIN)))
            name = f"{row['file'][:-4]}_{n}.png"; piece.save(f'{out}/crops/{name}')
            index.write(json.dumps({'file': name, 'kind': 'line', 'text': label, 'chat': row['chat'], 'pass': os.environ.get('IM_PASS', 'win'), 'width': piece.width, 'height': piece.height, 'lines': 1}, ensure_ascii=False) + '\n')
            count['lines kept'] += 1; count['of them, the reading itself was not exact'] += ''.join(label.split()) != read
for k, v in count.items(): print(f'{k}: {v}')
