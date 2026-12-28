# Makes pairs of (a piece of a screenshot, what it says) from LINE on the Android in the
# container: the places and the words come from what the app tells of its screen. Everything
# stays in the folder given; prints numbers only.
#   android_tree.py <folder> <tag of this pass> <most screens per chat> [most chats]
# IM_ADB is the adb command with what names the device, for example
#   IM_ADB='adb -s SERIAL'   (a phone on this machine; the default is 'adb')
#   IM_ADB='docker exec android adb'   (an Android in a container)
# Chats with unread messages are not opened (opening marks them as read), except communities.
import subprocess, re, sys, os, time, html, json, hashlib, io, collections, shlex
ADB = shlex.split(os.environ.get('IM_ADB', 'adb'))
from PIL import Image
out, tag, screens = sys.argv[1], sys.argv[2], int(sys.argv[3])
most = int(sys.argv[4]) if len(sys.argv) > 4 else 999
os.makedirs(out + '/crops', exist_ok=True)
MARGIN = 6          # as the reader cuts
KINDS = {'chat_ui_message_text': 'message', 'chat_ui_row_timestamp': 'time', 'chat_ui_row_sender': 'sender',
         'chat_ui_date_indicator_text': 'day', 'chat_ui_row_system_msg_text': 'notice', 'chat_ui_row_system_msg_date': 'notice_time',
         'chat_ui_row_read_count': 'read', 'header_title_count': 'count'}
PER_TEXT = {'message': 2, 'notice': 2, 'sender': 3, 'time': 2, 'day': 2, 'notice_time': 1, 'read': 2, 'count': 2}
def adb(*a, binary=False):
    r = subprocess.run([*ADB, *a], capture_output=True)
    return r.stdout if binary else r.stdout.decode('utf-8', 'replace')
def dump():
    for _ in range(5):
        x = adb('exec-out', 'uiautomator', 'dump', '/dev/tty')
        if '<hierarchy' in x: return x
        time.sleep(0.5)
    return ''
def nodes(xml):
    res = []
    for m in re.finditer(r'<node\b([^>]*?)/?>', xml):
        a = dict(re.findall(r'([\w:-]+)="([^"]*)"', m.group(1)))
        b = list(map(int, re.findall(r'-?\d+', a.get('bounds', '0 0 0 0'))))
        res.append((a.get('resource-id', '').split('/')[-1], html.unescape(a.get('text', '')), b))
    return res
def covers(xml):
    # What lies over the list of messages: an advertisement at the top of a community's chat,
    # the bar of a new message at the bottom. The app still tells of the rows under them, but
    # the picture shows the cover. These are the things with a name that come after the list
    # in the tree, overlap it and are not as large as it.
    depth = 0; all_ = []
    for m in re.finditer(r'<(/?)node\b([^>]*?)(/?)>', xml):
        if m.group(1): depth -= 1; continue
        a = dict(re.findall(r'([\w:-]+)="([^"]*)"', m.group(2)))
        all_.append((depth, a.get('resource-id', '').split('/')[-1], list(map(int, re.findall(r'-?\d+', a.get('bounds', '0 0 0 0'))))))
        if not m.group(3): depth += 1
    i = next((k for k, n in enumerate(all_) if n[1] == 'chathistory_message_list'), None)
    if i is None: return []
    L = all_[i][2]; end = next((k for k in range(i + 1, len(all_)) if all_[k][0] <= all_[i][0]), len(all_))
    return [b for _, rid, b in all_[end:] if rid and b != L and b[2] > b[0] and b[3] > b[1] and b[1] < L[3] and b[3] > L[1]]
# A group everyone has left bears this in place of a name.
NOBODY = {'沒有成員', 'No members', 'メンバーがいません', 'Empty chat'}
def chat_rows(xml):
    # The list of chats: where it is, and of each row its title, where to touch it and
    # whether it has unread messages. Older versions of the app name the list and the titles;
    # newer ones (drawn another way) name nothing but the mark of unread messages, so there
    # the list is the part that scrolls and holds rows that can be pressed.
    ns = nodes(xml)
    old = [n for n in ns if n[0] == 'chat_list_recycler_view']
    if old:
        L = old[0][2]
        # Unread messages of a community are no reason to stay out: nobody there is told who
        # has read what. Those of other chats are.
        unread = [n[2][1] for n in ns if n[0] == 'unread_message_count']
        rows = []
        for n in ns:
            if n[0] == 'name' and n[1] and n[2][1] >= L[1] and n[2][3] <= L[3]:
                y = (n[2][1] + n[2][3]) // 2
                rows.append((n[1], y, any(abs(u - y) < (n[2][3] - n[2][1]) * 1.5 + 20 for u in unread)))
        return L, rows
    depth = 0; all_ = []
    for m in re.finditer(r'<(/?)node\b([^>]*?)(/?)>', xml):
        if m.group(1): depth -= 1; continue
        a = dict(re.findall(r'([\w:-]+)="([^"]*)"', m.group(2)))
        all_.append((depth, a.get('resource-id', '').split('/')[-1], a.get('class', ''), list(map(int, re.findall(r'-?\d+', a.get('bounds', '0 0 0 0')))),
                     html.unescape(a.get('text', '')), a.get('clickable') == 'true', a.get('scrollable') == 'true'))
        if not m.group(3): depth += 1
    if not any(n[1] == 'bnb_chat' for n in all_) or any(n[1] == 'chathistory_message_list' for n in all_): return None, []
    for i, n in enumerate(all_):
        if not (n[6] and n[2].endswith('.View')): continue
        L = n[3]; rows = []; k = i + 1
        while k < len(all_) and all_[k][0] > n[0]:
            if all_[k][0] == n[0] + 1 and all_[k][5]:
                b = all_[k][3]; j = k + 1; texts = []; unread = False
                while j < len(all_) and all_[j][0] > all_[k][0]:
                    if all_[j][2].endswith('TextView') and all_[j][4]: texts.append(all_[j])
                    unread = unread or all_[j][1] == 'unread_count'
                    j += 1
                # a row of a chat: a title at its top left, something under it, whole in view
                if len(texts) >= 2 and b[1] >= L[1] and b[3] <= L[3] and b[3] - b[1] > 60:
                    # Groups everyone has left all bear the same words in place of a name: what else
                    # their row says (how many were in it, the last words, when) tells them apart.
                    title = texts[0][4]
                    if title.strip() in NOBODY: title += '|' + '|'.join(t[4] for t in texts[1:])
                    rows.append((title, (b[1] + b[3]) // 2, unread))
            k += 1
        if rows: return L, rows
    return None, []
have = collections.Counter(); index = open(out + '/data.jsonl', 'a')
if os.path.exists(out + '/data.jsonl'):
    for line in open(out + '/data.jsonl'):
        d = json.loads(line); have[(d['pass'], d['kind'], d['text'])] += 1
made = collections.Counter()
def take(chat):
    # A picture before and one after the app is asked what is on screen: a chat that gets a
    # new message in between moves, and what the app told is then no longer where it was.
    # Only pieces that look the same in both are kept.
    before = Image.open(io.BytesIO(adb('exec-out', 'screencap', '-p', binary=True))).convert('RGB')
    xml = dump(); ns = nodes(xml)
    ml = [n for n in ns if n[0] == 'chathistory_message_list']
    if not ml: return None
    im = Image.open(io.BytesIO(adb('exec-out', 'screencap', '-p', binary=True))).convert('RGB')
    lt, lb = ml[0][2][1], ml[0][2][3]
    over = covers(xml)
    seen = []
    for rid, text, b in ns:
        kind = KINDS.get(rid)
        if not kind or not text.strip(): continue
        seen.append(text)
        inside = b[1] >= lt + 2 and b[3] <= lb - 2 if kind != 'count' else True
        if not inside or b[2] - b[0] < 8 or b[3] - b[1] < 8: continue
        key = (tag, kind, text)
        if have[key] >= PER_TEXT[kind]: continue
        box = (max(0, b[0] - MARGIN), max(0, b[1] - MARGIN), min(im.width, b[2] + MARGIN), min(im.height, b[3] + MARGIN))
        if any(box[0] < c[2] and box[2] > c[0] and box[1] < c[3] and box[3] > c[1] for c in over): made['(covered, left out)'] += 1; continue
        piece = im.crop(box)
        if piece.tobytes() != before.crop(box).tobytes(): made['(moved, left out)'] += 1; continue
        if len(piece.getcolors(1 << 20) or [0, 0]) < 2: made['(blank, left out)'] += 1; continue
        have[key] += 1; made[kind] += 1
        name = hashlib.md5(f'{tag}|{chat}|{kind}|{text}|{b}'.encode()).hexdigest()[:16] + '.png'
        piece.save(f'{out}/crops/{name}')
        index.write(json.dumps({'file': name, 'kind': kind, 'text': text, 'chat': chat, 'pass': tag,
                                'width': box[2] - box[0], 'height': box[3] - box[1], 'at': box}, ensure_ascii=False) + '\n')
    index.flush()
    return hashlib.md5('|'.join(seen).encode()).hexdigest()
# LINE is started anew: left inside a chat by an earlier run, it would show no list of chats.
if os.environ.get('IM_RESTART', '1') == '1': adb('shell', 'am', 'force-stop', 'jp.naver.line.android'); time.sleep(1.0)
adb('shell', 'monkey', '-p', 'jp.naver.line.android', '1'); time.sleep(4.0)
# Chats read by an earlier run into the same folder are not read again; those found not worth
# reading (left_out.txt) neither, and no list for training takes them.
left_out = set(open(out + '/left_out.txt').read().split()) if os.path.exists(out + '/left_out.txt') else set()
earlier = {json.loads(l)['chat'] for l in open(out + '/data.jsonl', encoding='utf-8')} if os.path.exists(out + '/data.jsonl') else set()
def leave_out(chat):
    left_out.add(chat); open(out + '/left_out.txt', 'w').write('\n'.join(sorted(left_out)) + '\n')
done = set(); pages = 0; skipped = 0; shots = 0; backed = 0; tabbed = False; last_rows = None
while len(done) < most and pages < int(os.environ.get('IM_PAGES', '12')):
    xml = dump(); ns = nodes(xml); L, rows = chat_rows(xml)
    if L is None:
        # Inside a chat: one step back, twice at most.
        if any(n[0] == 'chathistory_message_list' for n in ns) and backed < 2 and not done:
            backed += 1; adb('shell', 'input', 'keyevent', '4'); time.sleep(1.5); continue
        # On another tab of the app: the tab of chats is pressed, once.
        tab = [n for n in ns if n[0] == 'bnb_chat']
        if tab and not tabbed and not done:
            tabbed = True; b = tab[0][2]; adb('shell', 'input', 'tap', str((b[0] + b[2]) // 2), str((b[1] + b[3]) // 2)); time.sleep(2.5); continue
        print('no chat list; on screen:', sorted({n[0] for n in ns if n[0]})[:10]); break
    MID = (L[0] + L[2]) // 2
    fresh = 0
    for title, y, unread in rows:
        chat = hashlib.md5(title.encode()).hexdigest()[:8]
        if chat in done or len(done) >= most: continue
        if chat in earlier or chat in left_out: done.add(chat); most += 1; continue
        done.add(chat); fresh += 1
        # A chat with unread messages is left alone: opening it would mark them as read.
        if unread: skipped += 1; continue
        adb('shell', 'input', 'tap', str(MID), str(y)); time.sleep(1.8)
        last = None; same = 0; written = made['message']
        for s_ in range(screens):
            mark = take(chat)
            if mark is None: break
            shots += 1
            same = same + 1 if mark == last else 0
            if same >= 2: break
            last = mark
            # Three screens with hardly a message written by anyone: an official account that sends
            # cards and pictures, or a chat nobody writes in. Not what the reader is to learn from.
            if s_ == 2 and made['message'] - written < 3: leave_out(chat); break
            adb('shell', 'input', 'swipe', str(MID), str(L[1] + (L[3] - L[1]) * 3 // 10), str(MID), str(L[1] + (L[3] - L[1]) * 7 // 10), '450'); time.sleep(1.0)
        # back to the list of chats: a step at a time, three at most (a keyboard, a viewer)
        for _ in range(3):
            adb('shell', 'input', 'keyevent', '4'); time.sleep(1.3)
            if chat_rows(dump())[0] is not None: break
        else:
            print('did not get back to the list of chats'); fresh = 0; break
        # the list may have moved while the chat was open: it is read anew
        break
    if fresh == 0:
        if not rows or all(hashlib.md5(t.encode()).hexdigest()[:8] in done for t, _, _ in rows):
            adb('shell', 'input', 'swipe', str(MID), str(L[1] + (L[3] - L[1]) * 8 // 10), str(MID), str(L[1] + (L[3] - L[1]) * 3 // 10), '500'); time.sleep(1.2); pages += 1
            if pages and rows and last_rows == [t for t, _, _ in rows]: break
            last_rows = [t for t, _, _ in rows]
        else: break
print('pass', tag, 'chats', len(done), 'left alone (unread)', skipped, 'screens', shots, 'pairs made', dict(made), 'total', sum(made.values()))
