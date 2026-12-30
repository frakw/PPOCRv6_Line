# Splits the pairs into what a reader of single lines is trained on and what it is judged by.
#   make_lists.py <real folders, with commas between> <synthetic folder> <out folder> [longest text, default 40]
# Writes, in the form PaddleOCR trains from (path <TAB> text, paths from the out folder's parent):
#   train_list.txt  val_list.txt   single lines no longer than the longest text
#   held.txt                       the chats held back, for synth/make.py to leave alone
#   outside.txt                    the characters no sign stands for (code point, lines left out for it)
#   eval_real.jsonl                every real piece of the chats held back, lines or not: what the
#                                  whole of finding lines and reading them is judged by
# Real chats are held back whole, so that no sentence is on both sides. Prints numbers only.
# A real folder may hold two lists of its own, one name to a line:
#   left_out.txt   chats that take no part (official accounts and the like)
#   excluded.txt   pieces (file names) whose label is known not to say what the picture shows;
#                  they take no part in training or in judging (collect/emoji_unlabelled.py)
# A picture a folder's data.jsonl names twice is taken once (twice with different words: not at all).
# DICT may name the model's inference.yml: a line with a character the model has no sign for is
# then left out of the lists (training passes such a character over in the label, which teaches
# the model to pass over what it sees). To read such characters the model needs a larger
# dictionary; leaving the lines out only stops it from learning to skip them. Needs PyYAML.
# ADDED may name a file of characters added to that dictionary (train/added_signs.txt), one to a
# line: they count as signs the model has.
# LINE_EMOJI says what becomes of a line with one of LINE's own emoji. The picture shows a small
# image there; the label has what the app tells in its place: on Android its name in brackets,
# as in "(moon grin)", on Windows and Mac U+FFFC. `sign` (the default) writes one U+FFFC for
# each, which the model then needs as a sign (ADDED); brackets somebody typed stay, and which
# is which the folder's line_emoji.txt says (collect/line_emoji.py; a piece it does not name is
# left out). `out` leaves every such line out.
# A real folder given with `:eval` after its name is held back whole: a source to judge by only.
# With a held.txt already in the out folder its chats stay held back, and a folder none of whose
# chats is in it (a source added since) gets chats of its own held back, the same way.
import sys, json, os, re, random, collections, unicodedata
real, synth, out = sys.argv[1], sys.argv[2], sys.argv[3]; longest = int(sys.argv[4]) if len(sys.argv) > 4 else 40
random.seed(7); os.makedirs(out, exist_ok=True)
base = os.path.dirname(os.path.abspath(out))
EVAL_ONLY = {f[:-5] for f in real.split(',') if f.endswith(':eval')}
REALS = [f[:-5] if f.endswith(':eval') else f for f in real.split(',')]
rel = lambda folder, name: os.path.relpath(os.path.join(os.path.abspath(folder), 'crops', name), base)
ALWAYS_ONE = {'time', 'sender', 'day', 'notice_time', 'count', 'read'}
rows = []; left = 0; excluded = collections.Counter()
for folder in REALS:
    # chats the collector was told to leave out of training (official accounts and the like)
    out_of = set(open(folder + '/left_out.txt').read().split()) if os.path.exists(folder + '/left_out.txt') else set()
    not_said = set(open(folder + '/excluded.txt').read().split()) if os.path.exists(folder + '/excluded.txt') else set()
    for l in open(folder + '/data.jsonl', encoding='utf-8'):
        r = json.loads(l)
        if r['chat'] in out_of: left += 1; continue
        if r['file'] in not_said: excluded[os.path.basename(folder.rstrip('/'))] += 1; continue
        # A chat read on two Androids has the same mark on both, so it is held back on both.
        if os.path.exists(f"{folder}/crops/{r['file']}"): rows.append(dict(r, folder=folder))
# A folder's record may name a picture twice (a collector that wrote a row again): the picture is
# taken once, so that no list holds it twice and no line counts double in a score; where the two
# rows do not say the same, the label is not sure and the picture takes no part.
seen = {}; twice = 0; unsure = set()
for r in rows:
    key = (r['folder'], r['file'])
    if key in seen:
        twice += 1
        if (seen[key]['text'], seen[key]['chat']) != (r['text'], r['chat']): unsure.add(key)
    else: seen[key] = r
rows = [r for key, r in seen.items() if key not in unsure]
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
def hold_back(sizes, total):
    # the smallest chats first, until about a seventh of the pieces
    took = set(); n = 0
    for chat, size in sorted(sizes.items(), key=lambda c: (c[1], c[0])):
        if n + size > total * 0.18 and took: continue
        took.add(chat); n += size
        if n >= total / 7: break
    return took
if kept is not None:
    held = kept & set(sizes)
    # The folders none of whose chats is held back, taken together: two sources may mark the
    # same chat the same way (LINE for Windows and for Mac do), and a chat is held back on both.
    fresh = [f for f in REALS if f not in EVAL_ONLY and not held & {r['chat'] for r in rows if r['folder'] == f}]
    own = collections.Counter(r['chat'] for r in rows if r['folder'] in fresh)
    if own:
        new = hold_back(own, sum(own.values())); held |= new
        for f in fresh:
            mine = collections.Counter(r['chat'] for r in rows if r['folder'] == f)
            print(f"  {os.path.basename(f.rstrip('/'))}: no chat was held back, now {len(new & set(mine))} of {len(mine)} chats with {sum(mine[c] for c in new if c in mine)} of {sum(mine.values())} pieces")
for folder in EVAL_ONLY: held |= {r['chat'] for r in rows if r['folder'] == folder}
if kept is not None or EVAL_ONLY: n = sum(sizes[c] for c in held)
for chat, size in ([] if kept is not None else sorted(((c, z) for c, z in sizes.items() if c not in held), key=lambda c: c[1])):
    if n + size > len(rows) * 0.18 and held: continue
    held.add(chat); n += size
    if n >= len(rows) / 7: break
# Another source (a computer) marks chats its own way, so the same chat cannot be told there:
# a line of at least four characters that says what a held-back piece says is left out of training.
squash = lambda t: ''.join(t.split())
held_words = {squash(r['text']) for r in rows if r['chat'] in held and len(squash(r['text'])) >= 4}
# Characters drawn like another that the dictionary holds are written as that one: a reader of
# pictures cannot tell them apart, and given both it writes the rarer one where the common one
# stands (a first run did: U+FE31 for every vertical bar, U+FF61 for the full stop). Measured by
# the shapes in the fonts used; the letters of Bopomofo that resemble rare characters stay.
ALIKE = str.maketrans({'\u22ef': '\u2026', '\u3127': '\u4e00', '\ufe31': '\uff5c', '\uff61': '\u3002', '\uff40': '`', '\uff3b': '[', '\uff3d': ']',
                       '\uff3e': '^', '\u203c': '!!', '\u7ff6': '\u7ff1'})
clean = lambda t: t.replace('\t', ' ').replace('\u202f', ' ').strip().translate(ALIKE)
LINE_EMOJI = os.environ.get('LINE_EMOJI', 'sign'); NAMED = re.compile(r'\(([a-z][a-z ]{1,20})\)'); SIGN = '\ufffc'
told = {}
for folder in REALS:
    if os.path.exists(folder + '/line_emoji.txt'):
        for l in open(folder + '/line_emoji.txt', encoding='utf-8'):
            if '\t' in l: told[(folder, l.split('\t')[0])] = l.rstrip('\n').split('\t')[1]
def line_emoji(r):
    # the row with its label as the lists take it, or None where the line is left out
    names = NAMED.findall(r['text'])
    if not names and SIGN not in r['text']: return r
    if LINE_EMOJI != 'sign': return None
    if not names: return r
    marks = iter(told.get((r['folder'], r['file']), ''))
    if len(told.get((r['folder'], r['file']), '')) != len(names): count['real: a name in brackets nobody looked at, left out'] += 1; return None
    return dict(r, text=NAMED.sub(lambda m: SIGN if next(marks) == 'e' else m.group(0), r['text']))
signs = None
if os.environ.get('DICT'):
    import yaml
    signs = set(yaml.safe_load(open(os.environ['DICT'], encoding='utf-8'))['PostProcess']['character_dict']) | {' '}
    if os.environ.get('ADDED'): signs |= set(open(os.environ['ADDED'], encoding='utf-8').read().split('\n')) - {''}
# (what joins or tints emoji and other marks that show nothing by themselves are no loss)
lacking = lambda t: {c for c in clean(t) if c not in signs and unicodedata.category(c) not in ('Mn', 'Me', 'Cf', 'Sk')} if signs is not None else set()
unknown = lambda t: bool(lacking(t))
outside = collections.Counter()      # the characters no sign stands for, by the lines lost to each: lists/check.py reads them
count = collections.Counter(); lists = {'train': [], 'val': []}
with open(out + '/eval_real.jsonl', 'w') as ev:
    for r in rows:
        side = 'val' if r['chat'] in held else 'train'
        if side == 'val': ev.write(json.dumps({k: v for k, v in dict(r, file=rel(r['folder'], r['file'])).items() if k != 'folder'}, ensure_ascii=False) + '\n'); count['eval_real pieces'] += 1
        if not single(r): count[f'real {side}: several lines, not for the lists'] += 1; continue
        r = line_emoji(r)
        if r is None: count[f"real {side}: one of LINE's own emoji, left out"] += 1; continue
        count[f"real {side}: lines with LINE's own emoji written as one sign"] += SIGN in r['text']
        if len(clean(r['text'])) > longest: count[f'real {side}: one line but longer than {longest}'] += 1; continue
        if unknown(r['text']): count[f'real {side}: a character the model has no sign for, left out'] += 1; outside.update(lacking(r['text'])); continue
        if side == 'train' and squash(r['text']) in held_words: count['real train: says what a held-back piece says, left out'] += 1; continue
        lists[side].append(f"{rel(r['folder'], r['file'])}\t{clean(r['text'])}"); count[f'real {side} lines'] += 1; count[f"  from {os.path.basename(r['folder'].rstrip('/'))} ({side})"] += 1
for one in synth.split(','):
    for l in open(one + '/data.jsonl'):
        r = json.loads(l)
        if r.get('lines', 1) != 1 or '\n' in r['text'] or not clean(r['text']): continue
        if len(clean(r['text'])) > longest: count[f'synthetic: longer than {longest}'] += 1; continue
        if unknown(r['text']): count['synthetic: a character the model has no sign for, left out'] += 1; outside.update(lacking(r['text'])); continue
        side = 'val' if random.random() < 0.03 else 'train'
        lists[side].append(f"{rel(one, r['file'])}\t{clean(r['text'])}"); count[f'synthetic {side} lines'] += 1
for side, lines in lists.items():
    random.shuffle(lines); open(f'{out}/{side}_list.txt', 'w').write('\n'.join(lines) + '\n')
# the lines held back, apart by where they come from: what each source is judged by
by = collections.defaultdict(list)
for l in lists['val']:
    by[l.split('/')[0] if not l.startswith('synth') else 'synth'].append(l)
for source, lines in by.items(): open(f'{out}/val_{source}.txt', 'w').write('\n'.join(lines) + '\n'); print(f'  val_{source}.txt: {len(lines)}')
open(out + '/outside.txt', 'w').write(''.join(f'U+{ord(c):04X}\t{n}\n' for c, n in sorted(outside.items())))
open(out + '/held.txt', 'w').write('\n'.join(sorted(held)) + '\n')
print('pieces of chats left out of training:', left)
print('rows that named a picture a second time, taken once:', twice, '| pictures whose two rows differ, left out:', len(unsure))
for source, number in sorted(excluded.items()): print(f'pieces of {source} whose label does not say what the picture shows, left out:', number)
print('chats', len(sizes), 'held back', len(held), 'with', n, 'of', len(rows), 'pieces')
for k, v in sorted(count.items()): print(f'  {k}: {v}')
chars = set(''.join(l.split('\t', 1)[1] for l in lists['train']))
print('  different characters in the training lines:', len(chars))
