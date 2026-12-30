# PPOCRv6_Line

A text recognition model for **LINE chat screens**: the recognition model of PP-OCRv6 small, fine-tuned on single lines of chat screens. 21 MB, runs on a CPU. [中文](README.md)

It is for where the place of a text is known and only the reading is missing: an app's UI tree says where each piece of text is, the piece is cut out of a screenshot, and the model reads it. [aletsch](https://github.com/frakw/aletsch) uses it this way (`--ocr http://host:port`).

## Quick start

Used below: Python 3.12, paddlepaddle 3.3.1, paddleocr 3.8.0 (the versions of `serve/Dockerfile`).

```bash
git clone https://github.com/frakw/PPOCRv6_Line.git
cd PPOCRv6_Line
pip install paddlepaddle==3.3.1 paddleocr==3.8.0
```

Read one line:

```python
from paddleocr import TextRecognition
model = TextRecognition(model_name="PP-OCRv6_small_rec", model_dir="model")
print(model.predict(input="sample.png", batch_size=1)[0]["rec_text"])   # 容卮羞貼征阻氣袞 (sample.png is a synthetic line of characters in random order)
```

Or as a local service that takes `POST /v1/chat/completions` (the picture as a data URL in the message) and answers with the text and how sure it is:

```bash
docker build -t ppocrv6-line serve
docker run -d --name ppocrv6-line -p 127.0.0.1:8096:8080 \
    -v "$PWD/model":/model -e PPOCR_REC_DIR=/model \
    -v ppocr-models:/root/.paddlex ppocrv6-line
curl -s http://127.0.0.1:8096/v1/chat/completions -H 'Content-Type: application/json' \
    -d "{\"messages\":[{\"role\":\"user\",\"content\":[{\"type\":\"image_url\",\"image_url\":{\"url\":\"data:image/png;base64,$(base64 < sample.png | tr -d '\n')\"}}]}]}"
```

```json
{"model": "PP-OCRv6_small", "choices": [{"index": 0, "message": {"role": "assistant", "content": "容卮羞貼征阻氣袞"}}], "confidence": 0.9989, "timings": {"seconds": 0.302}}
```

What `confidence` is good for, pictures of several lines and speed are under [Use](#use).

## What it reads

![seven synthetic lines](examples.png)

All seven lines of the picture are synthetic (characters in random order, no chat), from the top:

| The picture shows | Stock PP-OCRv6 small | v1.1 | v1.2 |
|---|---|---|---|
| ㄘㄥㄌㄟˋㄔㄠ | ちしカで\`イム | ち\`幺 | ㄘㄥㄌㄟˋㄔㄠ |
| marduk ㄇㄇㄇㄇㄇ | marduk∏∏nn | marduk n | marduk ㄇㄇㄇㄇㄇ |
| 賀界貪🕊🤪🤡🤪鈐肋杓～ | 賀界貪鈐肋杓～ | 賀界貪💖😛😂😜鈐肋杓～ | 賀界貪🕊🤪🤡🤪鈐肋杓～ |
| (ςOς) | () | (cOc) | (ςOς) |
| 𝕄𝕪ℂ𝕄 | MyCM | MyCM | 𝕄𝕪ℂ𝕄 |
| 惰背ㅋㅋㅋㅋ～ | 惰背ヨヨヨヨ～ | 惰背ココココ～ | 惰背ㅋㅋㅋㅋ～ |
| 、🌘 | 、0 | 、🌘 | 、🌔 ✗ |

The last line is one v1.2 gets wrong: the moon comes out in another phase, where v1.1 had it right. By "followed" the line still counts (which emoji it is does not matter); by "exact" it is wrong.

One kind of picture is not shown here: LINE's own emoji. On a synthetic line of seven characters, three of LINE's emoji and three characters, the stock model leaves the emoji out, v1.1 writes three unrelated emoji, and v1.2 writes U+FFFC three times (see the last section). Those small pictures were cut from private chat screens, so they are not published.

These lines were picked to show the difference and are not an average. Of 200 synthetic held-back lines drawn at random: on the 140 with characters added to the dictionary (Bopomofo, new emoji, parts of drawn faces, LINE's emoji) the stock model and v1.1 read none exactly and v1.2 read 135; on the 60 ordinary ones it is 42, 50 and 59. The numbers on real screens are in the next section.

## Results

Fifth round of fine-tuning (v1.2), trained on from v1.1: 112 characters more in the dictionary (emoji, Bopomofo, one sign for LINE's own emoji and others), more phone screens among the real lines (chats with emoji among them), and chats of LINE for Windows and for Mac held back to judge by. The chats it is judged on were held back whole, and no phrase of theirs was drawn into the synthetic lines.

**v1.2 against v1.1: can the content be followed**

From this version on the number to go by is **followed**. It is **computed by a program, not judged by human readers**: what does not change the meaning is folded away first (spaces, full and half width, upper and lower case, characters drawn alike such as 0 O o and l I 1, which emoji it is; a missing emoji is still wrong), then the edit distance between what was read and the label is taken, and a line counts as followed at a likeness of 85 % or more. The folding rules stand at the top of `eval/score.py`. "Exact" is the strict number, every character counted; it stays because it moves first when something goes wrong. "Character errors" is the edit distance after the same folding over the total length of the labels (lower is better; it was not measured without folding). All three come from `eval/score.py`, which reads the way the service does.

Why the leading number changed in this version, said plainly: in this version "exact" **fell** on the desktop and web sources (the table below), and line by line most of that is spaces; for keeping a chat, what matters is whether its content can be followed. Both numbers stand side by side, so judge for yourself. Where every character must be right (addresses, codes, account names, numbers), go by "exact": the folding takes O and 0, l and 1 for the same.

| Source | Lines | Followed v1.1 | Followed v1.2 | Exact v1.1 | Exact v1.2 | Character errors v1.1 | Character errors v1.2 |
|---|---|---|---|---|---|---|---|
| LINE for Android (a phone), single lines | 1954 | 99.3% | 99.8% | 97.9% | 98.6% | 0.29% | 0.15% |
| LINE for Android (a phone), lines cut from messages | 995 | 99.8% | 100% | 95.9% | 96.9% | 0.11% | 0.06% |
| LINE for Android (a phone), chats with emoji | 348 | 97.7% | 99.4% | 94.0% | 98.6% | 1.08% | 0.10% |
| LINE for Android (a phone), chats with emoji, lines cut from messages | 105 | 100% | 100% | 94.3% | 94.3% | 0.17% | 0.08% |
| LINE for Android (a phone), chats with emoji, second set | 70 | 100% | 100% | 97.1% | 94.3% | 0.47% | 0.00% |
| LINE for Android (a phone), chats with emoji, second set, lines cut from messages | 54 | 100% | 100% | 94.4% | 90.7% | 0.16% | 0.16% |
| LINE for Android (an emulator), single lines | 691 | 98.8% | 99.1% | 96.7% | 97.7% | 0.50% | 0.42% |
| LINE for Android (an emulator), lines cut from messages | 265 | 100% | 100% | 93.6% | 94.7% | 0.05% | 0.02% |
| LINE for Windows, first set | 1113 | 99.4% | 98.9% | 92.8% | 90.3% | 0.34% | 0.50% |
| LINE for Windows, second set (held back whole) | 1624 | 99.1% | 98.8% | 93.0% | 90.4% | 0.38% | 0.52% |
| LINE for Mac | 407 | 99.3% | 99.0% | 85.3% | 77.2% | 0.38% | 0.38% |
| LINE in Chrome, single lines | 833 | 99.4% | 99.4% | 96.0% | 95.1% | 0.63% | 0.81% |
| LINE in Chrome, lines cut from messages | 143 | 100% | 99.3% | 80.4% | 73.4% | 0.49% | 0.56% |
| **All real lines (different pictures)** | 8517 | 99.3% | 99.4% | 94.5% | 93.7% | 0.34% | 0.34% |
| Synthetic | 4576 | 89.5% | 100.0% | 80.6% | 98.8% | 3.34% | 0.01% |

The thirteen rows add up to 8,602 while "all real lines" is 8,517: 85 pictures stand twice in one and the same list (33 in the phone lists, 52 in the emulator lists); each row counts its list as it is, the total counts a picture once. The table by kind of line below is over those 8,517 pictures too.

| Kind of line (real, held back) | Lines | Followed v1.1 | Followed v1.2 |
|---|---|---|---|
| with an emoji | 73 | 78.1% | 91.8% |
| with Bopomofo | 8 | 50.0% | 75.0% |
| with an address | 143 | 100% | 100% |
| 1 or 2 characters | 558 | 97.7% | 98.8% |
| 26 characters or more | 469 | 99.4% | 99.4% |
| dark ground | 3747 | 99.2% | 99.7% |
| white or grey ground | 3133 | 99.2% | 98.9% |
| green ground | 784 | 99.9% | 99.9% |
| blue ground | 506 | 99.6% | 99.6% |
| red, yellow or brown ground | 347 | 98.6% | 99.1% |

Plainly:

* **The gain is on phones and on emoji**: lines with an emoji that can be followed went from 78 % to 92 %, and Bopomofo and the parts of drawn faces, which v1.1's dictionary lacked, are now read. Over all real lines v1.2 follows 25 lines that v1.1 did not and loses 16.
* **"Followed" is a little lower on Windows and Mac** (in the reading of the table above, the two Windows sets together: 11 lines lost, 2 won; Mac 2 lost, 1 won. A second reading, made to look at the lines one by one, gave 12 lost and 3 won: the same model, batched differently, differs on a line here and there). Those 12 lines were looked at one by one: in 4 the label lacks an emoji or a Bopomofo letter that the picture does show, and v1.2 is right; 6 are a rare Chinese character read as one that looks like it; 2 lose a punctuation mark or a few characters. Without the label faults it is 8 lost and 3 won, which at this number of lines cannot be told from noise, so the version is accepted by the rule set beforehand; but it is no gain.
* **"Exact" fell by 1 to 8 points on the desktop and web sources, nearly all of it spaces**: of the lines newly wrong, those that differ in spaces only are six in ten (Windows 54 of 94, Mac 23 of 38), and on Mac another third differ only in width or in characters drawn alike. It does not matter for keeping a chat's content; where every character must be right, v1.1 is the better one on the desktop.
* On the lines with a rare character misread the model itself is less sure (0.79 to 0.91); the `confidence` below finds them.
* One of LINE's own emoji is read as one sign, U+FFFC; only 2 real held-back lines hold one, so on real screens this is **hardly measured**; on drawn lines it is 100 %.
* Only 8 real held-back lines hold Bopomofo; take that number as a hint.
* Collected and judged on chats in Traditional Chinese with English only; other languages are not measured. Plain backgrounds only; pictured backgrounds are in neither the training nor the judging.

**In the checks made before publishing it was not found to write out chats it was trained on.** Checked with `eval/memorised.py`: given 1,000 pictures each of seven kinds that hold no text (blank bubbles, noise, piles of strokes, real lines blurred beyond reading, real lines cut off after their first characters), it wrote a whole text of a chat it was trained on, or six characters in a row of one, 0 times; with the right half of a line painted over, it still wrote three characters in a row of the hidden part on 1 of 1,000 lines it was trained on and on 1 of 1,000 it was not (a guess, then, not a memory); lines trained on and lines held back are read right 93.2 % against 92.9 % of the time, as sure at 0.9929 against 0.9933, which cannot be told apart. These checks show that the ways tried brought nothing out; they are no proof that no way can.

## Training data

171,756 lines to train on and 13,178 to judge by (8,602 real rows, which are 8,517 different pictures, and 4,576 synthetic lines), all single lines (the model reads one line of at most 40 characters).

| Source | Training lines |
|---|---|
| Synthetic: sentences of a chat | 50,763 |
| Synthetic: addresses, codes, letters that look alike (I l 1, O 0 o) | 42,102 |
| Synthetic: sentences with emoji | 29,795 |
| Synthetic: the characters added to the dictionary (Bopomofo, parts of drawn faces and others) | 22,180 |
| Synthetic: lines with a small picture of one of LINE's emoji pasted in | 2,528 |
| LINE for Android, a phone | 6,953 + 4,390 cut from messages of several lines |
| LINE for Android, an emulator | 4,231 + 1,936 cut from messages of several lines |
| LINE for Mac | 3,483 |
| LINE for Windows | 2,544 (another set of 1,624 lines is held back whole) |
| LINE in Chrome | 771 + 80 cut from messages of several lines |

Pieces whose picture shows an emoji the label lacks are left out (`collect/emoji_unlabelled.py`), and the labels pass the gate of `lists/check.py` before training.

The real lines are screens of private conversations: the UI tree gives place and text, and the piece is cut from a screenshot. Messages of several lines are cut into lines by `collect/cut_lines.py`: a model reads each line, what it read is laid against the known text of the message, and a line is kept only where both its ends fit; its label is the known text, so it is right also where the model misread. **They are not here and will not be published**; only the counts, the method and the code are. Chats of official accounts are left out of training.

## Use

Starting the service and one request are under [Quick start](#quick-start).

It takes `POST /v1/chat/completions` (the picture as a data URL in the message) and answers with the text in it, and with a `confidence` (0 to 1, the least sure line of a picture). On the real held-back lines (the 8,602 rows of the lists, 552 of them wrong counted the strict way): 5 % are at 0.96 or less, and a third of those are wrong (139 of the 552 wrong rows); 15 % are at 0.989 or less, which finds half of the wrong lines. Being sure is not being right: the other half of the wrong lines are above 0.989, most of them a matter of spaces. Nothing is kept. Texts of several lines have their lines found by the stock PP-OCRv6 detector, which is fetched when the service first starts. A message in a chat bubble does not need it: `collect/cut.py` cuts its lines at the blank rows between them, and that is how v1.1's whole messages in the last section were measured.

**Speed (CPU only).** Intel Core i9-10900 (2.8 GHz, ten cores, a desktop of 2020), PaddlePaddle 3.3.1 / PaddleOCR 3.8.0 in a container, the v1.2 model, 300 single-line pieces of phone chats (7 characters on average), measured after a warm-up.

| Cores and threads given to the container | One line at a time: mean | Median | 95 % of lines within | A batch of 16 | Memory after loading |
|---|---|---|---|---|---|
| 1 | 62 ms | 62 ms | 92 ms | 12 lines a second | about 520 MB |
| 4 | 25 ms | 26 ms | 47 ms | 34 lines a second | about 520 MB |

Other work was running on that machine at the time, so the numbers are on the slow side; it was measured once. A batch of 16 is no faster than one line at a time (every line of a batch is padded to the widest). Loading the model takes about 2 seconds. This is PaddleOCR reading a line directly; the service also loads the detector and takes more memory, which was not measured. The service's image is about 1.7 GB. For the example request above (one line of 340×65) the service reported 0.3 seconds, on its first request.

## Train it yourself

| Folder | What it does |
|---|---|
| `model/` | The fine-tuned model as exported (PaddleOCR's inference format) |
| `synth/make.py` | The generator of synthetic lines: made-up chat text drawn with Android's fonts in the measured colours and sizes; texts of several lines also give each line. `IM_HARD=1` draws addresses, codes and letters that look alike instead, `IM_EMOJI=file` adds emoji to the sentences |
| `collect/android_tree.py` | Collects from LINE on an Android reached with adb (UI tree + screenshots), leaving out what is covered or changed between two screenshots; chats with unread messages are not opened |
| `collect/cut.py` | Cuts a message into its lines without a model: a bubble is of one colour and the rows between two lines are blank; the frame and round corners of the bubble are left out first |
| `collect/cut_lines.py` | Turns real messages of several lines into single lines to train on, the labels laid back from the known text of the message |
| `collect/screens.py` | The same pieces, cut from screens kept earlier (picture + UI tree); a model reads the pieces that are one line for certain to confirm that picture and tree belong together, and a screen where they do not is left out whole |
| `collect/window_rows.py`, `align_rows.py`, `trim_edges.py` | Rows of LINE for Windows / Mac (one sentence to a message) cut into lines: the detector finds the lines, what was read is laid against the known text, lines with unsure ends are left out |
| `collect/line_emoji.py` | Whether a name in brackets in a label is one of LINE's own emoji or typed letters, decided by the picture and written to the folder's `line_emoji.txt` |
| `collect/line_emoji_pictures.py` | Cuts the small picture out of pieces whose label names one of LINE's own emoji, for `synth/make_added.py` to paste into drawn lines (the pictures stay on the machine and are not published) |
| `synth/make_added.py` | Draws lines for the added characters that are no emoji (Bopomofo, parts of faces drawn with letters, fancy alphabets and so on), and lines with a picture of one of LINE's emoji pasted in |
| `train/widen.py`, `train/added_signs.txt` | The characters added to the dictionary, and what widens the output of a trained model for them |
| `collect/emoji_unlabelled.py` | Finds the pieces whose picture shows an emoji the label lacks (labels taken from the text of a web page do), and lists them in the folder's `excluded.txt`; deletes nothing |
| `lists/make_lists.py`, `lists/build.sh` | Training and validation lists (PaddleOCR's format), whole chats held back; pieces listed in `excluded.txt` and lines with a character the model's dictionary lacks are left out; a source added since the last lists gets chats of its own held back, and a folder named with `:eval` is used to judge by only. `build.sh` runs these steps the same way each time |
| `train/` | The `Dockerfile` of the training image and `train.sh` (train, evaluate, export with PaddleOCR's tools) |
| `eval/` | `score.py` gives "followed" and "exact", sets two models side by side and holds the exam by kind of line; `census.py` sorts every wrong line into a kind; `memorised.py` checks that the model does not write out chats it was trained on; `messages.py` judges single lines and whole messages (the results of v1.1); also judging through the service and errors by kind of character; numbers only, never the text of a chat |
| `serve/` | The HTTP service above |

```bash
# fonts: put Roboto-Regular.ttf and NotoSansCJK-Regular.ttc into data/fonts
IM_FONTS=data/fonts python3 synth/make.py data/synth 20000
IM_FONTS=data/fonts IM_HARD=1 python3 synth/make.py data/synth_hard 20000
python3 lists/make_lists.py data/real data/synth,data/synth_hard data/lists      # data/real is what you collected
docker build -t im-train train
# pretrained weights: put PP-OCRv6_small_rec_pretrained.pdparams (see PaddleOCR's list of models) into work/
bash train/train.sh train 6 0.00005 128        # v1.1: six epochs on 140,000 lines, 45 minutes on an RTX 3090
bash train/train.sh export /im/work/out/best_accuracy /im/work/infer
```

Emoji are optional: put Android's `NotoColorEmojiLegacy.ttf` into `data/fonts`, write the emoji of the model's dictionary (`character_dict` in `model/inference.yml`) into a file, make one more set with `IM_EMOJI=that file`, and add its folder after a comma to the second argument of `make_lists.py`.

Real messages of several lines are cut into lines, and a model judged, in the image of the service:

```bash
docker run --rm -v "$PWD":/w -e PPOCR_REC_DIR=/w/model ppocrv6-line python /w/collect/cut_lines.py /w/data/real /w/data/real_cut
docker run --rm -v "$PWD":/w -e PPOCR_REC_DIR=/w/model ppocrv6-line python /w/eval/messages.py /w/data/lists/eval_real.jsonl /w/data /w/data/lists
```

Synthetic lines alone work too: give `make_lists.py` a folder with an empty `data.jsonl` as the real one. The generator needs `/usr/share/dict/words`.

## The dictionary of v1.2 and the one sign for LINE's own emoji

This is how v1.2 was trained; v1.1 has the dictionary it had.

* **112 characters are added to the dictionary** (18,820 in all), listed in `train/added_signs.txt` and put after the last of PP-OCRv6's own, so no character there was changes its number. A character of a label that the dictionary lacks is passed over in training, which teaches the model to see it and write nothing; that is why the earlier versions cannot read them.
  * 35 emoji seen on real chat screens and missing from the dictionary (U+1F923, U+1F979, U+1F972, U+1F914 among them).
  * 1 sign, U+FFFC (see the next point).
  * 36 letters of Bopomofo (U+3105–U+3129; ㄧ is always written as the Chinese character 一, the two being drawn alike) and the tone marks ˊ ˇ ˋ ˙ ˉ: the dictionary had none of them, and chats in Taiwan are full of them ("好ㄉ", "ㄏㄏ").
  * 35 more characters seen on real screens: parts of faces drawn with letters (д, ฅ, ՞ and others), signs of frames used for drawing (︻╦╤), letters of mathematics used as a fancy alphabet (𝐘𝐞𝐥𝐨𝐰, ℂ𝕄𝕒𝕖𝕙𝕚𝕞𝕣𝕤𝕥𝕪: only those that were seen), the Korean letters ㅁ and ㅋ, two rare Chinese characters. Ten more that were meant to be added (⋯, ‼, ［］, ｡, ｀, ＾, ︱ among them) are drawn like a character the dictionary already holds; a label now writes the one it holds (`lists/make_lists.py`), since the model could only guess between them.
  * Not added: U+2800 (the blank of Braille, which shows nothing; lines with it are not trained on); combining marks, characters without width and the skin tones of emoji (they show nothing by themselves, and in a label they are only passed over).
* **Synthetic lines for these characters**: `synth/make_added.py` makes 250 lines for each (in Android's fonts; 80 more for each of the 57 that the Mac's PingFang holds), Bopomofo the ways it is written in chats: one letter in place of a character, the same letter over and over, syllables spelled out with their tones. Microsoft JhengHei, the font of Windows, was not used (no file of it to draw with).
* **Synthetic lines for LINE's emoji**: only about a hundred real lines hold U+FFFC, so 65 small pictures of LINE's emoji (31 different ones) were cut from the collected screens (`collect/line_emoji_pictures.py`) and pasted into 2,598 drawn lines (2,528 to train on, 70 to judge by). The pictures come from private chat screens and are not published; they are few kinds, and an emoji without colour cannot be cut this way, so how well the model knows an emoji it has not seen is not known.
* **One of LINE's own emoji is read as one sign, U+FFFC** (OBJECT REPLACEMENT CHARACTER). On screen it is a small picture with no Unicode character of its own; Android's UI tree writes its name in brackets (as in `(moon grin)`), Windows and Mac give U+FFFC. The model does not tell which emoji it is: it writes one U+FFFC for any of them. Brackets somebody typed are left as they are: `collect/line_emoji.py` decides by the picture (where the letters can be read, they were typed).
* **For programs that use the model**: the dictionary travels with the model, in `character_dict` of `model/inference.yml`; loaded through PaddleOCR or this project's service the new one is used without a change to the program. A copy of the dictionary kept elsewhere must be replaced. A U+FFFC in the output says "one of LINE's own emoji is here": show it as whatever you like (`[emoji]`, say) or keep it; most fonts have no glyph for it, so shown as it is it may be blank or a box.
* Training goes on from v1.1's weights: `train/widen.py` widens the output (every row there was stays where it was; a new character begins as the average of the emoji the model knows, and less likely than they are), so that widened and not yet trained the model reads exactly what v1.1 reads.

```bash
bash lists/build.sh lists8 lists6                              # the lists; REAL, SYNTH, CHECK: see the head of build.sh
bash train/train.sh widen /im/work/v1.1 /im/work/v1.1-wide      # work/v1.1.pdparams: the training weights of v1.1
LISTS=lists8 FROM=/im/work/v1.1-wide OUT=out5 EVERY=1000 bash train/train.sh train 6 0.00005 128   # v1.2: 170,000 lines, 1 h 50 min on an RTX 3090
LISTS=lists8 bash train/train.sh export /im/work/out5/best_accuracy /im/work/infer5
```

**Judging now reads the way the service does.** PaddleOCR's training configuration squeezes every line into 320×48 when it judges, which flattens a long line; the exported model, in use, reads a line in its own shape. `train/train.sh` now judges in the line's own shape, one line at a time, so the numbers are what a user gets (`SQUEEZE=1` brings the old way back, to compare). The same v1.1 on the same held-back lines: Chrome cut lines 77.6 % → 91.6 %, the new Windows lines 95.1 % → 97.6 %, all held-back lines 97.0 % → 98.3 %. Numbers in the tables that were taken while training are of the old way.

Training itself still follows PaddleOCR (a line wider than 320 is squeezed). `SCALES='[[320,32],[320,48],[320,64],[640,48]]'` gives long lines one more size, which they fit; it runs, but no whole model has been trained with it yet, so it is not the default.

## The numbers of v1.1 as published (the strict way; v1.2 was not measured again this way)

Fourth round of fine-tuning (v1.1), against the stock PP-OCRv6_small_rec and the release before (v1.0).

**Single lines read exactly**

| Source | Lines | Stock | v1.0 | v1.1 |
|---|---|---|---|---|
| LINE for Android (a phone), texts of one line | 1954 | 94.0% | 97.7% | 97.9% |
| LINE for Android (an emulator), texts of one line | 691 | 93.3% | 96.5% | 96.7% |
| LINE for Android (a phone), lines cut from messages of several | 995 | 93.9% | 96.4% | 96.7% |
| LINE for Android (an emulator), lines cut from messages of several | 265 | 90.6% | 91.3% | 95.5% |
| LINE in Chrome, texts of one line | 848 | 94.3% | 96.6% | 96.2% |
| LINE in Chrome, lines cut from messages of several | 192 | 62.0% | 92.7% | 75.0% |
| Synthetic | 2500 | 74.3% | 87.2% | 98.0% |

Measured with the `model/` here and `eval/messages.py`, one line at a time, where every character counts: a space, a full-width for a half-width character or a capital letter that differs makes the line wrong.

**Whole messages (LINE for Android, 1681 of them, 470 of several lines; the lines cut by `collect/cut.py`, without a detector)**

| Messages exact (spaces and the width of characters aside) | Stock | v1.0 | v1.1 |
|---|---|---|---|
| Messages of one line (1211) | 97.0% | 97.8% | 98.2% |
| Messages of several lines (470) | 87.0% | 88.3% | 90.4% |
| All (1681) | 94.2% | 95.1% | 96.0% |

With spaces and widths counted too, all of them: 82.2% → 85.2% → 86.7%.

Plainly:

* v1.1 gains little over v1.0: one more message right in a hundred. It comes from the lines cut from real messages of several lines that were added to training, and from letters that look alike: a small l read as a capital I and a capital O read as 0 are gone.
* **A capital I is still often read as a small l** (18 times in the messages held back), mostly in addresses and codes, where nothing around tells which it is.
* **Emoji are still mostly not read.** The synthetic lines of v1.1 draw them with Android's own, but LINE on a phone appears to draw another set, so it did not learn them.
* **The two Chrome rows are lower in v1.1 than in v1.0**, nearly all of it emoji read that the label does not have: the pictures of those lines do hold a coloured drawing (30 of 38), and the text the page gives lacks it. So the label is short, not the reading wrong. This was checked afterwards: of the 1,637 Chrome text lines not one label holds an emoji, because the collector takes the page's plain text and LINE's web version draws emoji as pictures; at least 108 lines show an emoji the label lacks (a sheet of them was looked at). Those lines teach a model to skip emoji, and will be left out of, or collected again for, the next version.
* Messages of several lines stay the weakest: one in ten is wrong. The longer a message, the likelier one character in it is.
* Lines from LINE for Mac and for Windows were trained on only, none held back, so those two are **not measured**. On lines trained on, v1.1 is level with v1.0 (Mac 98.0% against 98.4%, Windows 97.0% against 97.4%).
* Sender names and notices were measured for v1.0 only (through `serve/`, lines found by the stock detector): 92% → 95% and 85% → 92%.
* LINE's own emoji are private-use characters no model can write.
* Collected and judged on chats in Traditional Chinese and English only.

## Licence

Apache License 2.0. The model derives from PP-OCRv6_small_rec of [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) (Apache 2.0). Not affiliated with LINE; LINE is a trademark of its owner.
