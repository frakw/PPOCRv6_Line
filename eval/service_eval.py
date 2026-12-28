# How well a model reads the pieces of a set: numbers only.  service_eval.py <folder> <url> <how many> [pass]
import sys, json, base64, urllib.request, random, difflib, collections, concurrent.futures as cf
folder, url, n = sys.argv[1], sys.argv[2], int(sys.argv[3]); only = sys.argv[4] if len(sys.argv) > 4 else None
rows = [json.loads(l) for l in open(folder + '/data.jsonl')]
rows = [r for r in rows if not only or r['pass'] == only]
random.seed(1); random.shuffle(rows)
by = collections.defaultdict(list)
for r in rows:
    if len(by[r['kind']]) < n: by[r['kind']].append(r)
norm = lambda s: ''.join((s or '').split())
def ask(r):
    data = open(f"{folder}/crops/{r['file']}", 'rb').read()
    body = {'messages': [{'role': 'user', 'content': [{'type': 'text', 'text': 'OCR:'}, {'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,' + base64.b64encode(data).decode()}}]}], 'temperature': 0, 'max_tokens': 2000}
    try:
        a = json.load(urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode(), {'Content-Type': 'application/json'}), timeout=120))['choices'][0]['message']['content'] or ''
    except Exception: a = ''
    return norm(r['text']), norm(a)
for kind, items in sorted(by.items()):
    with cf.ThreadPoolExecutor(4) as ex: res = list(ex.map(ask, items))
    exact = sum(a == b for a, b in res); chars = sum(len(a) for a, _ in res)
    right = sum(difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() * len(a) for a, b in res)
    print(f"{kind:12s} n {len(res):4d} exact {100 * exact / len(res):3.0f}%  characters {100 * right / max(chars, 1):3.0f}%  avg length {chars / len(res):.0f}")
