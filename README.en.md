# PPOCRv6_Line

A text recognition model for **LINE chat screens**: the recognition model of PP-OCRv6 small, fine-tuned on single lines of chat screens. 21 MB, runs on a CPU. [中文](README.md)

It is for where the place of a text is known and only the reading is missing: an app's UI tree says where each piece of text is, the piece is cut out of a screenshot, and the model reads it. [aletsch](https://github.com/frakw/aletsch) uses it this way (`--ocr http://host:port`).

## Results

Third round of fine-tuning, against the stock PP-OCRv6_small_rec. The chats it is judged on were held back whole, and no phrase of theirs was drawn into the synthetic lines.

**Single lines read exactly**

| Source | Lines | Stock | PPOCRv6_Line |
|---|---|---|---|
| LINE for Android (a phone) | 1939 | 93.9% | 97.7% |
| LINE for Android (an emulator) | 689 | 93.3% | 96.5% |
| LINE in Chrome | 803 | 95.6% | 97.9% |
| Synthetic | 1504 | 74.5% | 98.2% |
| All | 4935 | 88.2% | 97.7% |

Measured with the `model/` here and `eval/errors.py`, where every character counts: a space, a full-width for a half-width character or a capital letter that differs makes the line wrong. PaddleOCR's own evaluation tool does not count spaces; on the same lines it gives 91.8% → 98.8%.

**Whole messages (several lines too; lines found by the stock detector)**

| | Stock | PPOCRv6_Line |
|---|---|---|
| Messages exact | about 90% | about 90% |
| Sender names exact | 92% | 95% |
| Notices exact | 85% | 92% |

Plainly:

* On real single lines about half the errors are gone (from 4 to 7 wrong lines in a hundred to 2 to 4). About a third of what is left differs only in a space or in the width of a character.
* **Whole messages did not get better**: what holds them back is finding and joining lines, not reading, and that part is still the stock detector.
* The synthetic row gains most, mainly from a way of writing common in chats that the stock model drops (spaces between Chinese words).
* More real data in rounds two and three did not raise real single lines much further.
* The table of whole messages was measured when the model was trained, not again after publishing.
* Lines from LINE for Mac and for Windows were trained on only, none held back, so those two are **not measured**.
* LINE's own emoji are private-use characters no model can write.
* Collected and judged on chats in Traditional Chinese and English only.

## Training data

67,043 lines to train on and 4,935 to judge by, all single lines (the model reads one line of at most 25 characters).

| Source | Training lines |
|---|---|
| Synthetic (the generator here) | 48,201 |
| LINE for Android, a phone | 5,204 |
| LINE for Android, an emulator | 4,727 |
| LINE for Mac | 4,289 |
| LINE for Windows | 3,852 |
| LINE in Chrome | 770 |

The real lines are screens of private conversations: the UI tree gives place and text, and the piece is cut from a screenshot. **They are not here and will not be published**; only the counts, the method and the code are. Chats of official accounts are left out of training.

## Use

As a local service:

```bash
docker build -t ppocrv6-line serve
docker run -d --name ppocrv6-line -p 127.0.0.1:8096:8080 \
    -v "$PWD/model":/model -e PPOCR_REC_DIR=/model \
    -v ppocr-models:/root/.paddlex ppocrv6-line
```

It takes `POST /v1/chat/completions` (the picture as a data URL in the message) and answers with the text in it. Nothing is kept. Texts of several lines have their lines found by the stock PP-OCRv6 detector, which is fetched when the service first starts.

Or one line with PaddleOCR directly:

```python
from paddleocr import TextRecognition
model = TextRecognition(model_name="PP-OCRv6_small_rec", model_dir="model")
print(model.predict(input="line.png", batch_size=1)[0]["rec_text"])
```

## Train it yourself

| Folder | What it does |
|---|---|
| `model/` | The fine-tuned model as exported (PaddleOCR's inference format) |
| `synth/make.py` | The generator of synthetic lines: made-up chat text drawn with Android's fonts in the measured colours and sizes; texts of several lines also give each line |
| `collect/android_tree.py` | Collects from LINE on an Android reached with adb (UI tree + screenshots), leaving out what is covered or changed between two screenshots; chats with unread messages are not opened |
| `lists/make_lists.py` | Training and validation lists (PaddleOCR's format), whole chats held back |
| `train/` | The `Dockerfile` of the training image and `train.sh` (train, evaluate, export with PaddleOCR's tools) |
| `eval/` | Judging through the service, errors by kind of character; numbers only, never the text of a chat |
| `serve/` | The HTTP service above |

```bash
# fonts: put Roboto-Regular.ttf and NotoSansCJK-Regular.ttc into data/fonts
IM_FONTS=data/fonts python3 synth/make.py data/synth 20000
python3 lists/make_lists.py data/real data/synth data/lists      # data/real is what you collected
docker build -t im-train train
# pretrained weights: put PP-OCRv6_small_rec_pretrained.pdparams (see PaddleOCR's list of models) into work/
bash train/train.sh train 5 0.00005 128        # five epochs took ten minutes on an RTX 3090
bash train/train.sh export /im/work/out/best_accuracy /im/work/infer
```

Synthetic lines alone work too: give `make_lists.py` a folder with an empty `data.jsonl` as the real one. The generator needs `/usr/share/dict/words`.

## Licence

Apache License 2.0. The model derives from PP-OCRv6_small_rec of [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) (Apache 2.0). Not affiliated with LINE; LINE is a trademark of its owner.
