# Which kinds of characters a recognition model gets wrong on the single lines held back.
# Prints numbers only: kinds of characters, never the characters of a chat themselves.
#   errors.py <list file> <folder the paths are from> [folder of a model of one's own]
import sys, collections, difflib, unicodedata
from paddleocr import TextRecognition
lines = [l.rstrip('\n').split('\t', 1) for l in open(sys.argv[1], encoding='utf-8') if '\t' in l]
model = TextRecognition(model_name='PP-OCRv6_small_rec', model_dir=sys.argv[3] if len(sys.argv) > 3 else None)
def kind(c):
    o = ord(c)
    if 0xE000 <= o <= 0xF8FF or o >= 0xF0000: return 'private (the app\'s own emoji)'
    if o >= 0x1F000 or 0x2600 <= o <= 0x27BF or o in (0xFE0F, 0x200D): return 'emoji'
    if 0x4E00 <= o <= 0x9FFF: return 'Chinese'
    if 0x3040 <= o <= 0x30FF: return 'kana'
    if 0xAC00 <= o <= 0xD7AF: return 'hangul'
    if c.isascii() and c.isalpha(): return 'Latin letter'
    if c.isdigit(): return 'digit'
    if c == ' ': return 'space'
    cat = unicodedata.category(c)
    if cat[0] in 'PS': return 'punctuation, wide' if o > 0x2000 else 'punctuation, narrow'
    return 'other ' + cat
total = collections.Counter(); lost = collections.Counter(); swapped = collections.Counter(); came = collections.Counter(); pairs = collections.Counter()
wrong = only_space = only_width = only_case = 0
fold = lambda s: unicodedata.normalize('NFKC', s)
for path, truth in lines:
    read = model.predict(input=f'{sys.argv[2]}/{path}', batch_size=1)[0]['rec_text']
    for c in truth: total[kind(c)] += 1
    if read == truth: continue
    wrong += 1
    if ''.join(read.split()) == ''.join(truth.split()): only_space += 1; continue
    if fold(''.join(read.split())) == fold(''.join(truth.split())): only_width += 1; continue
    if read.lower() == truth.lower(): only_case += 1
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, truth, read, autojunk=False).get_opcodes():
        if op == 'delete':
            for c in truth[i1:i2]: lost[kind(c)] += 1
        elif op == 'insert':
            for c in read[j1:j2]: came[kind(c)] += 1
        elif op == 'replace':
            for c in truth[i1:i2]: swapped[kind(c)] += 1
            if i2 - i1 == 1 and j2 - j1 == 1: pairs[kind(truth[i1]) + ' read as ' + kind(read[j1])] += 1
print(f'lines {len(lines)}, not exact {wrong}: only spaces differ {only_space}, only the width of characters differs {only_width}, only upper/lower case {only_case}')
print('characters by kind:', dict(total.most_common()))
print('missing from the reading:', dict(lost.most_common()))
print('read as something else:', dict(swapped.most_common()))
print('read but not there:', dict(came.most_common()))
print('one for one:', dict(pairs.most_common(8)))
