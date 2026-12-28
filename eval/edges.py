# Are the labels of lines cut from whole rows right at their two ends? Another model than the one
# that laid them out reads the pieces; where it differs from the label at an end only, the end
# of the label may be one character off. Numbers only.
#   edges.py <folder with data.jsonl and crops/> [model, default PP-OCRv5_server_rec]
import sys, json, collections, difflib
from paddleocr import TextRecognition
m = TextRecognition(model_name=sys.argv[2] if len(sys.argv) > 2 else 'PP-OCRv5_server_rec')
sq = lambda s: ''.join(s.split()); c = collections.Counter()
for l in open(sys.argv[1] + '/data.jsonl', encoding='utf-8'):
    r = json.loads(l); t = sq(r['text']); g = sq(m.predict(input=f"{sys.argv[1]}/crops/{r['file']}", batch_size=1)[0]['rec_text'])
    c['lines'] += 1
    if t == g: c['the other model reads the same'] += 1; continue
    ops = [o for o in difflib.SequenceMatcher(None, t, g, autojunk=False).get_opcodes() if o[0] != 'equal']
    first = any(o[1] == 0 or o[3] == 0 for o in ops); last = any(o[2] == len(t) or o[4] == len(g) for o in ops)
    if len(g) > len(t) and (first or last): c['other model reads MORE at an end (label may be short)'] += 1
    elif len(g) < len(t) and (first or last): c['other model reads LESS at an end (label may be long, or it missed)'] += 1
    elif first or last: c['differs at an end, same length'] += 1
    else: c['differs in the middle only'] += 1
for k, v in c.items(): print(v, k)
