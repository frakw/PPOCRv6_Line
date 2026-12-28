# Why whole pieces (texts of several lines too) are not read exactly: lines found, read and
# put together the way the service does it. Numbers only.
#   errors_whole.py <jsonl of pieces> <folder the paths are from> [kind, default message]
import sys, json, collections, difflib, unicodedata
sys.path.insert(0, '/srv'); import server
from PIL import Image
want = sys.argv[3] if len(sys.argv) > 3 else 'message'
rows = [json.loads(l) for l in open(sys.argv[1], encoding='utf-8')]
rows = [r for r in rows if r['kind'] == want]
squash = lambda s: ''.join(s.split()); fold = lambda s: unicodedata.normalize('NFKC', squash(s))
def special(c):
    o = ord(c); return 0xE000 <= o <= 0xF8FF or o >= 0x1F000 or 0x2600 <= o <= 0x27BF or o in (0xFE0F, 0x200D)
why = collections.Counter(); by_lines = collections.Counter(); bad_lines = collections.Counter()
for r in rows:
    truth = r['text']; read = server.read(Image.open(f"{sys.argv[2]}/{r['file']}"))
    many = 'several lines' if r['height'] > 110 or '\n' in truth else 'one line'
    by_lines[many] += 1
    if read == truth: why['exact'] += 1; continue
    if squash(read) == squash(truth): why['only spaces or line breaks differ'] += 1; continue
    if fold(read) == fold(truth): why['only the width of characters differs'] += 1; continue
    bad_lines[many] += 1
    a, b = fold(truth), fold(read)
    ops = [o for o in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if o[0] != 'equal']
    gone = sum(i2 - i1 for op, i1, i2, j1, j2 in ops if op == 'delete'); new = sum(j2 - j1 for op, i1, i2, j1, j2 in ops if op == 'insert')
    touched = ''.join(a[i1:i2] for _, i1, i2, _, _ in ops)
    if touched and all(special(c) for c in touched) and not new: why['only emoji or the app\'s own signs missing or misread'] += 1
    elif sorted(a) == sorted(b): why['same characters in another order (lines put together wrongly)'] += 1
    elif gone >= 4 and gone > 3 * max(new, 1): why['a stretch of four characters or more missing (a line not found?)'] += 1
    elif new >= 4 and new > 3 * max(gone, 1): why['a stretch of four characters or more too many'] += 1
    elif len(ops) <= 2 and max(len(a), len(b)) - difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() * (len(a) + len(b)) / 2 <= 2: why['one or two characters wrong'] += 1
    else: why['more than that wrong'] += 1
print(want, 'pieces', len(rows), dict(by_lines), '| really wrong by lines:', dict(bad_lines))
for k, v in why.most_common(): print(f'  {v:4d}  {k}')
