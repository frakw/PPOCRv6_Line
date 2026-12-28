# PPOCRv6_Line

專門讀 **LINE 聊天畫面**的文字辨識模型：以 PP-OCRv6 small 的辨識模型為基礎，用聊天畫面的單行文字微調。21 MB，CPU 就能跑。 [English](README.en.md)

它是給「知道字在哪裡、只需要有人把字讀出來」的場合用的：App 的畫面樹會說出每段文字的位置，把那一小塊切下來交給模型讀。[aletsch](https://github.com/frakw/aletsch) 就是這樣用它（`--ocr http://host:port`）。

## 成績

第三輪微調，與原版 PP-OCRv6_small_rec 比較。評分用的聊天整個保留不參與訓練，合成資料也沒有抽用它們的句子。

**單行，整行完全正確的比例**

| 來源 | 行數 | 原版 | PPOCRv6_Line |
|---|---|---|---|
| LINE for Android（實機） | 1939 | 93.9% | 97.7% |
| LINE for Android（模擬器） | 689 | 93.3% | 96.5% |
| LINE 網頁版（Chrome） | 803 | 95.6% | 97.9% |
| 合成 | 1504 | 74.5% | 98.2% |
| 全部 | 4935 | 88.2% | 97.7% |

這是用這裡的 `model/` 與 `eval/errors.py` 量的，比對時一個字元都不放過：空格、全形半形、大小寫不同都算錯。PaddleOCR 自己的評分工具不計空格，用它量同一批資料是 91.8% → 98.8%。

**整則訊息（含多行，先由原版偵測模型找行；訊息 500 則、傳送者 310、通知 74，透過 `serve/` 量）**

| | 原版 | PPOCRv6_Line |
|---|---|---|
| 訊息完全正確 | 約 90% | 約 90% |
| 傳送者名稱完全正確 | 92% | 95% |
| 系統通知完全正確 | 85% | 92% |

老實說：

* 在真實畫面的單行上，錯誤大約少了一半（每百行錯 4 到 7 行，降到 2 到 4 行）。剩下的錯誤裡約三分之一只差在空格或全形半形。
* **整則訊息沒有進步**，卡在找行與拼行，不是讀字；那一段用的仍是原版偵測模型。
* 合成資料那一列進步最大，主要是學會了聊天裡常見、原版會漏掉的寫法（中文字之間夾空格）。
* 第二、三輪加了更多真實資料，真實單行的成績沒有再明顯往上。
* LINE for Mac 與 Windows 的資料只用於訓練，沒有保留評分用的部分，所以這兩個平台**沒有量過**。
* LINE 自己的表情符號是私用字元，任何模型都寫不出來。
* 只針對繁體中文加英文的聊天收集與評分；其他語言沒有量過。

## 訓練資料

共 67,043 行訓練、4,935 行評分，全部是單行（辨識模型一次讀一行，最長 25 字）。

| 來源 | 訓練行數 |
|---|---|
| 合成（本專案的產生器） | 48,201 |
| LINE for Android，實機 | 5,204 |
| LINE for Android，模擬器 | 4,727 |
| LINE for Mac | 4,289 |
| LINE for Windows | 3,852 |
| LINE 網頁版（Chrome） | 770 |

真實資料是私人對話的畫面：畫面樹給出位置與文字，從截圖切下對應的小塊。**這些資料不在這裡，也不會公開**；這裡只有數量、做法與程式。官方帳號的聊天不納入訓練。

## 用法

把它當成本機服務跑起來：

```bash
docker build -t ppocrv6-line serve
docker run -d --name ppocrv6-line -p 127.0.0.1:8096:8080 \
    -v "$PWD/model":/model -e PPOCR_REC_DIR=/model \
    -v ppocr-models:/root/.paddlex ppocrv6-line
```

服務收 `POST /v1/chat/completions`（圖片以 data URL 放在訊息裡），回傳圖裡的字。不保存任何東西。多行文字由原版 PP-OCRv6 偵測模型先找行，第一次啟動時會自動下載。

或直接用 PaddleOCR 讀一行：

```python
from paddleocr import TextRecognition
model = TextRecognition(model_name="PP-OCRv6_small_rec", model_dir="model")
print(model.predict(input="sample.png", batch_size=1)[0]["rec_text"])   # sample.png 是合成的一行
```

## 自己訓練

| 資料夾 | 做什麼 |
|---|---|
| `model/` | 微調後匯出的模型（PaddleOCR 推論格式） |
| `synth/make.py` | 合成資料產生器：用 Android 的字型、量測到的顏色與字級畫出虛構的聊天文字；多行的也會另外給出每一行 |
| `collect/android_tree.py` | 從 adb 連著的 Android 上的 LINE 收集（畫面樹 + 截圖），略過被東西蓋住或兩次截圖間變動的部分；不開有未讀訊息的聊天 |
| `lists/make_lists.py` | 分成訓練與評分清單（PaddleOCR 格式），整個聊天一起保留 |
| `train/` | 訓練映像檔的 `Dockerfile` 與 `train.sh`（訓練、評分、匯出，用 PaddleOCR 自己的工具） |
| `eval/` | 透過服務評分、依字元種類分析錯誤；只印數字，不印聊天內容 |
| `serve/` | 上面那個 HTTP 服務 |

```bash
# 字型：把 Roboto-Regular.ttf 與 NotoSansCJK-Regular.ttc 放進 data/fonts
IM_FONTS=data/fonts python3 synth/make.py data/synth 20000
python3 lists/make_lists.py data/real data/synth data/lists      # data/real 是你自己收集的
docker build -t im-train train
# 預訓練權重：把 PP-OCRv6_small_rec_pretrained.pdparams（見 PaddleOCR 的模型列表）放到 work/
bash train/train.sh train 5 0.00005 128        # 五個 epoch，RTX 3090 約十分鐘
bash train/train.sh export /im/work/out/best_accuracy /im/work/infer
```

只有合成資料也能跑：`make_lists.py` 的真實資料夾給一個只有空 `data.jsonl` 的資料夾即可。合成器需要 `/usr/share/dict/words`。

## 授權

Apache License 2.0。模型衍生自 [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) 的 PP-OCRv6_small_rec（Apache 2.0）。與 LINE 及其公司無關；LINE 是其所有者的商標。
