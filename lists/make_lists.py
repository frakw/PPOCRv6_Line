# Splits the pairs into what a reader of single lines is trained on and what it is judged by.
#   make_lists.py <real folders, with commas between> <synthetic folder> <out folder> [longest text, default 40]
# Writes, in the form PaddleOCR trains from (path <TAB> text, paths from the out folder's parent):
#   train_list.txt  val_list.txt   single lines no longer than the longest text
#   held.txt                       the chats held back, for synth/make.py to leave alone
#   eval_real.jsonl                every real piece of the chats held back, lines or not: what the
#                                  whole of finding lines and reading them is judged by
# Real chats are held back whole, so that no sentence is on both sides. Prints numbers only.
import sys, json, os, random, collections
real, synth, out = sys.argv[1], sys.argv[2], sys.argv[3]; longest = int(sys.argv[4]) if len(sys.argv) > 4 else 40
random.seed(7); os.makedirs(out, exist_ok=True)
base = os.path.dirname(os.path.abspath(out))
REALS = real.split(',')
rel = lambda folder, name: os.path.relpath(os.path.join(os.path.abspath(folder), 'crops', name), base)
ALWAYS_ONE = {'time', 'sender', 'day', 'notice_time', 'count', 'read'}
rows = []; left = 0
for folder in REALS:
    # chats the collector was told to leave out of training (official accounts and the like)
    out_of = set(open(folder + '/left_out.txt').read().split()) if os.path.exists(folder + '/left_out.txt') else set()
    for l in open(folder + '/data.jsonl', encoding='utf-8'):
        r = json.loads(l)
        if r['chat'] in out_of: left += 1; continue
        # A chat read on two Androids has the same mark on both, so it is held back on both.
        if os.path.exists(f"{folder}/crops/{r['file']}"): rows.append(dict(r, folder=folder))
# how high one line of each kind is in each look of the screen: the commonest height of short texts
one = {}
for key in {(r['pass'], r['kind']) for r in rows}:
    h = collections.Counter(r['height'] for r in rows if (r['pass'], r['kind']) == key and len(r['text']) <= 6 and '\n' not in r['text'])
    if h: one[key] = h.most_common(1)[0][0]
def single(r):
    if '\n' in r['text']: return False
    if r['kind'] == 'line': return True
    if r['kind'] in ALWAYS_ONE: return True
    return (r['pass'], r['kind']) in one and r['height'] <= one[(r['pass'], r['kind'])] * 1.25
# chats held back: the smallest ones first, until about a seventh of the pieces
sizes = collections.Counter(r['chat'] for r in rows); held = set(); n = 0
kept = set(open(out + '/held.txt').read().split()) if os.path.exists(out + '/held.txt') else None
if kept is not None:
    held = kept & set(sizes); n = sum(sizes[c] for c in held)
for chat, size in ([] if kept is not None else sorted(sizes.items(), key=lambda c: c[1])):
    if n + size > len(rows) * 0.18 and held: continue
    held.add(chat); n += size
    if n >= len(rows) / 7: break
# Another source (a computer) marks chats its own way, so the same chat cannot be told there:
# a line of at least four characters that says what a held-back piece says is left out of training.
squash = lambda t: ''.join(t.split())
held_words = {squash(r['text']) for r in rows if r['chat'] in held and len(squash(r['text'])) >= 4}
clean = lambda t: t.replace('\t', ' ').replace('\u202f', ' ').strip()
count = collections.Counter(); lists = {'train': [], 'val': []}
with open(out + '/eval_real.jsonl', 'w') as ev:
    for r in rows:
        side = 'val' if r['chat'] in held else 'train'
        if side == 'val': ev.write(json.dumps({k: v for k, v in dict(r, file=rel(r['folder'], r['file'])).items() if k != 'folder'}, ensure_ascii=False) + '\n'); count['eval_real pieces'] += 1
        if not single(r): count[f'real {side}: several lines, not for the lists'] += 1; continue
        if len(clean(r['text'])) > longest: count[f'real {side}: one line but longer than {longest}'] += 1; continue
        if side == 'train' and squash(r['text']) in held_words: count['real train: says what a held-back piece says, left out'] += 1; continue
        lists[side].append(f"{rel(r['folder'], r['file'])}\t{clean(r['text'])}"); count[f'real {side} lines'] += 1; count[f"  from {os.path.basename(r['folder'].rstrip('/'))} ({side})"] += 1
for one in synth.split(','):
    for l in open(one + '/data.jsonl'):
        r = json.loads(l)
        if r.get('lines', 1) != 1 or '\n' in r['text'] or not clean(r['text']): continue
        if len(clean(r['text'])) > longest: count[f'synthetic: longer than {longest}'] += 1; continue
        side = 'val' if random.random() < 0.03 else 'train'
        lists[side].append(f"{rel(one, r['file'])}\t{clean(r['text'])}"); count[f'synthetic {side} lines'] += 1
for side, lines in lists.items():
    random.shuffle(lines); open(f'{out}/{side}_list.txt', 'w').write('\n'.join(lines) + '\n')
# the lines held back, apart by where they come from: what each source is judged by
by = collections.defaultdict(list)
for l in lists['val']:
    by[l.split('/')[0] if not l.startswith('synth') else 'synth'].append(l)
for source, lines in by.items(): open(f'{out}/val_{source}.txt', 'w').write('\n'.join(lines) + '\n'); print(f'  val_{source}.txt: {len(lines)}')
open(out + '/held.txt', 'w').write('\n'.join(sorted(held)) + '\n')
print('pieces of chats left out of training:', left)
print('chats', len(sizes), 'held back', len(held), 'with', n, 'of', len(rows), 'pieces')
for k, v in sorted(count.items()): print(f'  {k}: {v}')
chars = set(''.join(l.split('\t', 1)[1] for l in lists['train']))
print('  different characters in the training lines:', len(chars))
