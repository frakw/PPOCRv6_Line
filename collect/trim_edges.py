# Keeps the lines cut from whole rows whose two ends are sure: another model than the one that
# laid them out reads each piece, and a line is left out where that reading differs from the
# label at an end (the label may be a character short or long there). Numbers only.
#   trim_edges.py <folder with data.jsonl and crops/> <out data file> [model, default PP-OCRv5_server_rec]
import sys, json, collections, difflib
from paddleocr import TextRecognition
m = TextRecognition(model_name=sys.argv[3] if len(sys.argv) > 3 else 'PP-OCRv5_server_rec')
sq = lambda s: ''.join(s.split()); c = collections.Counter()
with open(sys.argv[2], 'w') as out:
    for l in open(sys.argv[1] + '/data.jsonl', encoding='utf-8'):
        r = json.loads(l); t = sq(r['text']); g = sq(m.predict(input=f"{sys.argv[1]}/crops/{r['file']}", batch_size=1)[0]['rec_text'])
        c['lines'] += 1
        ops = [o for o in difflib.SequenceMatcher(None, t, g, autojunk=False).get_opcodes() if o[0] != 'equal']
        at_end = any(o[1] == 0 or o[3] == 0 or o[2] == len(t) or o[4] == len(g) for o in ops)
        if at_end: c['left out: the other model differs at an end'] += 1; continue
        c['kept: the other model reads the same' if not ops else 'kept: differs in the middle only'] += 1
        out.write(l)
for k, v in c.items(): print(v, k)
