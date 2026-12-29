# Finds the pieces whose picture shows an emoji that the label does not hold, and writes their
# file names into excluded.txt of the folder, which lists/make_lists.py leaves out of training
# and of judging. Nothing is deleted.
#   emoji_unlabelled.py <folder with data.jsonl and crops/> [more folders]     (needs opencv)
# This is what a collector does that takes the text of a page and not the pictures in it: LINE in
# a browser draws emoji as pictures, so `innerText` has the words without them. A model trained
# on such pairs learns to pass emoji over.
# An emoji is told by its colour: text is grey, white or black on a bubble of one colour, and a
# stretch about half a line high that has a colour of its own is none of those. Links are blue
# and made of thin strokes; a blue stretch counts only where it is filled like a picture, not
# like letters. Where in doubt the piece is left out: a line less to learn from costs little, a
# wrong label teaches something wrong. Not found this way: an emoji without colour (white, grey,
# black), and one of the bubble's own hue. Prints numbers only.
import sys, json, collections
import numpy as np, cv2

def emoji(c):
    o = ord(c)
    return o >= 0x1F000 or 0x2600 <= o <= 0x27BF or 0x2300 <= o <= 0x23FF or 0x2B00 <= o <= 0x2BFF or 0xE000 <= o <= 0xF8FF

def coloured(im):
    """How many stretches of the picture look like an emoji: (not blue, blue but filled)."""
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV).astype(int)
    strong = (hsv[..., 1] > 60) & (hsv[..., 2] > 70)
    # The bubble may be coloured itself (one's own messages are): what has the hue of the
    # commonest colour of the picture is the bubble and the soft edges of the letters on it.
    colours, numbers = np.unique(im.reshape(-1, 3) // 8, axis=0, return_counts=True)
    ground = cv2.cvtColor(np.uint8([[colours[numbers.argmax()] * 8 + 4]]), cv2.COLOR_BGR2HSV)[0, 0].astype(int)
    if ground[1] > 40:
        away = np.abs(hsv[..., 0] - ground[0]); away = np.minimum(away, 180 - away)
        strong &= away > 14
    blue = (hsv[..., 0] >= 95) & (hsv[..., 0] <= 135)
    # The edges of a blue link on a coloured bubble have the hues between the two.
    if ground[1] > 40 and ground[0] < 95: blue |= (hsv[..., 0] > ground[0]) & (hsv[..., 0] < 95)
    line = min(im.shape[0], 24); found = [0, 0]
    for which, mask in enumerate((strong & ~blue, strong & blue)):
        n, _, stats, _ = cv2.connectedComponentsWithStats(cv2.dilate(mask.astype(np.uint8), np.ones((3, 3), np.uint8)))
        for i in range(1, n):
            x, y, w, h, area = stats[i]
            if area < 0.15 * line * line or h < 0.45 * line: continue
            if which == 1:
                # letters of a link: wide runs of thin strokes. A picture: about square and filled.
                filled = mask[y:y + h, x:x + w].mean()
                if w > 1.6 * h or filled < 0.45: continue
            found[which] += 1
    return found

for folder in sys.argv[1:]:
    count = collections.Counter(); out = []
    for l in open(folder + '/data.jsonl', encoding='utf-8'):
        r = json.loads(l)
        im = cv2.imread(f"{folder}/crops/{r['file']}")
        if im is None: continue
        count['pieces'] += 1
        if any(emoji(ch) for ch in r['text']): count['label holds an emoji, kept'] += 1; continue
        other, blue = coloured(im)
        if other: count['excluded: a coloured stretch the label does not name'] += 1
        elif blue: count['excluded: a blue stretch filled like a picture'] += 1
        else: count['kept'] += 1; continue
        count[f"  excluded, of kind {r['kind']}"] += 1
        out.append(r['file'])
    open(folder + '/excluded.txt', 'w').write('\n'.join(sorted(out)) + ('\n' if out else ''))
    print(folder.rstrip('/').split('/')[-1])
    for k, v in count.items(): print(f'{v:7d}  {k}')
