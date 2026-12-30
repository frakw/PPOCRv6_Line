# The gate at the end of lists/build.sh: the labels of the lists are checked before anything is
# trained on them, and the build fails, with counts, where a check does.
#   check.py <folder of the lists>     (DICT, ADDED as for make_lists.py; ALLOWED: see 1)
#   1 outside     no line may be lost without notice to a character the dictionary lacks: every
#                 such character (outside.txt of make_lists.py) must stand in ALLOWED (default
#                 lists/outside_allowed.txt, code points known to be left out and why), or be
#                 added to the dictionary
#   2 look-alike  no character added to the dictionary may be another form of one it holds (NFKC),
#                 nor one of those make_lists.py writes as another (its ALIKE); two such in a
#                 dictionary teach the model to write the rarer for the common one
#   3 one form    no label of the lists may hold a character of ALIKE, a tab or a narrow space,
#                 or one neither the dictionary nor ADDED holds: labels come in one form, the
#                 form eval/score.py folds what is read to
#   4 once        no picture may stand twice in the training list or in the list to judge by: a
#                 line that counts double moves a score, and the per-source lists then no longer
#                 add up to the total (lists8 had 85 such among the held-back lines)
# Pictures that show a colour emoji the label lacks are marked before the lists are made
# (CHECK of build.sh, collect/emoji_unlabelled.py); their number is printed by make_lists.py.
# Prints numbers and code points only.
import sys, os, re, collections, unicodedata
import yaml
out = sys.argv[1]; here = os.path.dirname(os.path.abspath(__file__))
stock = set(yaml.safe_load(open(os.environ.get('DICT') or 'model/inference.yml', encoding='utf-8'))['PostProcess']['character_dict'])
added_file = os.environ.get('ADDED', 'train/added_signs.txt')
added = [l for l in open(added_file, encoding='utf-8').read().split('\n') if l] if added_file else []
stock -= set(added)      # (a model already widened holds them in its own dictionary)
alike = dict(re.findall(r"'\\u([0-9a-f]{4})': '([^']*)'", re.search(r'ALIKE = str\.maketrans\(\{(.*?)\}\)', open(here + '/make_lists.py', encoding='utf-8').read(), re.S).group(1)))
alike = {chr(int(k, 16)): v for k, v in alike.items()}
allowed = set()
for l in open(os.environ.get('ALLOWED', here + '/outside_allowed.txt'), encoding='utf-8'):
    allowed |= {chr(int(c, 16)) for c in re.findall(r'U\+([0-9A-Fa-f]{4,6})', l.split('#')[0])}
cp = lambda c: f'U+{ord(c):04X}'
# other forms by NFKC that are not drawn like the plain one, measured in the fonts: letters of
# mathematics used as a fancy alphabet, emoji (a character in a coloured square), and U+FE3B,
# a bracket turned on its side
DRAWN_APART = lambda c: 0x1D400 <= ord(c) <= 0x1D7FF or 0x2100 <= ord(c) <= 0x214F or ord(c) >= 0x1F000 or c == '\ufe3b'
failed = []
# 1
lost = [(chr(int(l.split('\t')[0][2:], 16)), int(l.split('\t')[1])) for l in open(out + '/outside.txt', encoding='utf-8') if l.strip()] if os.path.exists(out + '/outside.txt') else []
new = [(c, n) for c, n in lost if c not in allowed]
print(f"1 outside: {len(lost)} characters without a sign cost lines, {len(lost) - len(new)} of them known and allowed, {len(new)} not")
if new: failed.append('outside'); print('    not allowed (lines lost): ' + ' '.join(f'{cp(c)} ({n})' for c, n in sorted(new, key=lambda x: -x[1])))
# 2
twice = [c for c in added if len(c) != 1 or added.count(c) > 1 or c in stock]
forms = [c for c in added if len(c) == 1 and (f := unicodedata.normalize('NFKC', c)) != c and all(x in stock or x in added for x in f) and not DRAWN_APART(c)]
mapped = [c for c in added if c in alike]
print(f"2 look-alike: of {len(added)} characters added, {len(twice)} twice or already there, {len(forms)} another form of one the dictionary holds, {len(mapped)} written as another by make_lists.py")
if twice or forms or mapped: failed.append('look-alike'); print('    ' + ' '.join(cp(c) for c in twice + forms + mapped if len(c) == 1))
# 3
signs = stock | set(added) | {' '}; bad = collections.Counter(); lines = 0
for part in ('train_list.txt', 'val_list.txt'):
    for l in open(f'{out}/{part}', encoding='utf-8'):
        t = l.rstrip('\n').partition('\t')[2]; lines += 1
        if '\t' in t or '\u202f' in t or t != t.strip(): bad['a tab, a narrow space or a space at an end'] += 1
        if any(c in alike for c in t): bad['a character that is written as another'] += 1
        if any(c not in signs and unicodedata.category(c) not in ('Mn', 'Me', 'Cf', 'Sk') for c in t): bad['a character without a sign'] += 1
print(f"3 one form: {lines} labels, {sum(bad.values())} not in the one form" + ''.join(f'; {k}: {v}' for k, v in bad.items()))
if bad: failed.append('one form')
# 4
again = {}
for part in ('train_list.txt', 'val_list.txt'):
    names = collections.Counter(l.split('\t')[0] for l in open(f'{out}/{part}', encoding='utf-8') if l.strip())
    again[part] = sum(n - 1 for n in names.values() if n > 1)
print(f"4 once: {again['train_list.txt']} pictures a second time in the training list, {again['val_list.txt']} in the list to judge by")
if any(again.values()): failed.append('once')
if failed: sys.exit('the labels fail: ' + ', '.join(failed))
print('the labels pass')
