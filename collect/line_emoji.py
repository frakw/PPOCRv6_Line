# Tells, for every piece whose label holds a name in brackets like "(moon grin)", whether the
# picture shows one of LINE's own emoji there (a small image; the app tells its name in the
# text) or letters somebody typed. Writes line_emoji.txt into the folder, a line to a piece:
#   <file> <TAB> one letter for each name in the label, in order: e (an emoji) or t (typed)
# lists/make_lists.py writes U+FFFC for each `e` and leaves each `t` as it is.
#   line_emoji.py <folder with data.jsonl and crops/> [more folders]
#   (run in the image of the service, PPOCR_REC_DIR naming the model that reads)
# The picture decides: a model reads the piece, and a name whose letters are in the reading was
# typed. A piece that may hold several lines is read as the service reads it (lines found, then
# read).
# Prints numbers only.
import sys, os, re, json, collections
import numpy
sys.path.insert(0, '/srv'); import server
from PIL import Image
NAMED = re.compile(r'\(([a-z][a-z ]{1,20})\)')
letters = lambda s: ''.join(c for c in s.lower() if c.isalnum())
for folder in sys.argv[1:]:
    count = collections.Counter(); names = set()
    with open(folder + '/line_emoji.txt', 'w', encoding='utf-8') as out:
        for l in open(folder + '/data.jsonl', encoding='utf-8'):
            r = json.loads(l); found = NAMED.findall(r['text']); path = f"{folder}/crops/{r['file']}"
            if not found or not os.path.exists(path): continue
            count['pieces with a name in brackets'] += 1
            pixels = numpy.asarray(Image.open(path).convert('RGB'))[:, :, ::-1].copy()
            with server.TURN:
                if r['kind'] == 'line':
                    read = server.LINE.predict(input=pixels, batch_size=1)[0]['rec_text']
                else:
                    read = ''.join(server.WHOLE.predict(pixels)[0]['rec_texts'])
            read = letters(read); marks = []
            for name in found:
                # typed where the reading has the letters; each stretch of the reading counts once
                at = read.find(letters(name))
                if at >= 0: read = read[:at] + '\0' + read[at + len(letters(name)):]; marks.append('t'); count['names typed as letters'] += 1
                else: marks.append('e'); count["names that are one of LINE's own emoji"] += 1; names.add(name)
            out.write(f"{r['file']}\t{''.join(marks)}\n")
    print(folder.rstrip('/').split('/')[-1])
    for k, v in count.items(): print(f'{v:7d}  {k}')
    print(f'{len(names):7d}  different emoji names')
