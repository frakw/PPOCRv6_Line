# PPOCRv6_Line

專門讀 **LINE 聊天畫面**的文字辨識模型：以 PP-OCRv6 small 的辨識模型為基礎，用聊天畫面的單行文字微調。21 MB，CPU 就能跑。 [English](README.en.md)

它是給「知道字在哪裡、只需要有人把字讀出來」的場合用的：App 的畫面樹會說出每段文字的位置，把那一小塊切下來交給模型讀。[aletsch](https://github.com/frakw/aletsch) 就是這樣用它（`--ocr http://host:port`）。

## 成績

第四輪微調（v1.1），與原版 PP-OCRv6_small_rec、上一版（v1.0）比較。評分用的聊天整個保留不參與訓練，合成資料也沒有抽用它們的句子。

**單行，整行完全正確的比例**

| 來源 | 行數 | 原版 | v1.0 | v1.1 |
|---|---|---|---|---|
| LINE for Android（實機），單行的文字 | 1954 | 94.0% | 97.7% | 97.9% |
| LINE for Android（模擬器），單行的文字 | 691 | 93.3% | 96.5% | 96.7% |
| LINE for Android（實機），多行訊息切出的行 | 995 | 93.9% | 96.4% | 96.7% |
| LINE for Android（模擬器），多行訊息切出的行 | 265 | 90.6% | 91.3% | 95.5% |
| LINE 網頁版（Chrome），單行的文字 | 848 | 94.3% | 96.6% | 96.2% |
| LINE 網頁版（Chrome），多行訊息切出的行 | 192 | 62.0% | 92.7% | 75.0% |
| 合成 | 2500 | 74.3% | 87.2% | 98.0% |

這是用這裡的 `model/` 與 `eval/messages.py` 量的，一次讀一行，比對時一個字元都不放過：空格、全形半形、大小寫不同都算錯。

**整則訊息（LINE for Android，1681 則，其中 470 則有好幾行；行由 `collect/cut.py` 切出，不用偵測模型）**

| 整則完全正確（不計空格與全形半形） | 原版 | v1.0 | v1.1 |
|---|---|---|---|
| 只有一行的訊息（1211） | 97.0% | 97.8% | 98.2% |
| 好幾行的訊息（470） | 87.0% | 88.3% | 90.4% |
| 全部（1681） | 94.2% | 95.1% | 96.0% |

連空格與全形半形都算的話，全部是 82.2% → 85.2% → 86.7%。

老實說：

* v1.1 比 v1.0 的進步不大：整則訊息每一百則多對一則。主要來自加進訓練的、從真實多行訊息切出的行，以及長相相近的字母：小寫 l 讀成大寫 I、大寫 O 讀成 0 這兩種錯沒有了。
* **大寫 I 仍常讀成小寫 l**（留下的訊息裡 18 次），多半在網址與代碼裡，沒有上下文可猜。
* **表情符號仍大多讀不出來**。v1.1 的合成資料用 Android 系統的表情符號畫，但 LINE 在手機上畫的看來是另一套，所以沒有學到。
* **Chrome 那兩列 v1.1 比 v1.0 低**，幾乎都是「讀出了標籤裡沒有的表情符號」：那些行的圖片裡確實有彩色的圖（38 行裡 30 行），而網頁給的文字裡沒有它。也就是說是標籤少了，不是讀錯。事後已確認：Chrome 的 1,637 行文字標籤裡沒有任何一個表情符號，因為收集程式取的是網頁的純文字，而 LINE 網頁版把表情符號畫成圖片；圖上有表情符號而標籤沒有的至少 108 行（實際看過其中一批）。這些行會教模型跳過表情符號，下一版會剔除或重新收集。
* 好幾行的訊息仍是最弱的：每十則錯一則。訊息越長，越容易至少錯一個字。
* LINE for Mac 與 Windows 的資料只用於訓練，沒有保留評分用的部分，所以這兩個平台**沒有量過**。訓練過的行上，v1.1 與 v1.0 相當（Mac 98.0% 對 98.4%，Windows 97.0% 對 97.4%）。
* 傳送者名稱與系統通知只在 v1.0 量過（透過 `serve/`，行由原版偵測模型找）：92% → 95%、85% → 92%。
* LINE 自己的表情符號是私用字元，任何模型都寫不出來。
* 只針對繁體中文加英文的聊天收集與評分；其他語言沒有量過。

## 訓練資料

共 140,107 行訓練、8,575 行評分，全部是單行（辨識模型一次讀一行，最長 40 字）。

| 來源 | 訓練行數 |
|---|---|
| 合成：一般的聊天句子 | 50,910 |
| 合成：網址、代碼、長相相近的字母（I l 1、O 0 o） | 42,130 |
| 合成：帶表情符號的句子 | 22,395 |
| LINE for Android，實機 | 5,253 + 多行訊息切出的 3,133 |
| LINE for Android，模擬器 | 4,756 + 多行訊息切出的 2,015 |
| LINE for Mac | 4,527 |
| LINE for Windows | 4,101 |
| LINE 網頁版（Chrome） | 807 + 多行訊息切出的 80 |

真實資料是私人對話的畫面：畫面樹給出位置與文字，從截圖切下對應的小塊。好幾行的訊息由 `collect/cut_lines.py` 切成行：模型先讀每一行，再把讀到的字對回訊息已知的全文，行的兩端都對得上才留下，標籤用已知的全文，所以模型讀錯的地方標籤仍是對的。**這些資料不在這裡，也不會公開**；這裡只有數量、做法與程式。官方帳號的聊天不納入訓練。

## 用法

把它當成本機服務跑起來：

```bash
docker build -t ppocrv6-line serve
docker run -d --name ppocrv6-line -p 127.0.0.1:8096:8080 \
    -v "$PWD/model":/model -e PPOCR_REC_DIR=/model \
    -v ppocr-models:/root/.paddlex ppocrv6-line
```

服務收 `POST /v1/chat/completions`（圖片以 data URL 放在訊息裡），回傳圖裡的字。不保存任何東西。多行文字由原版 PP-OCRv6 偵測模型先找行，第一次啟動時會自動下載。聊天泡泡裡的訊息不必用它：`collect/cut.py` 靠行與行之間的空白列切行，上面整則訊息的成績就是這樣量的。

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
| `synth/make.py` | 合成資料產生器：用 Android 的字型、量測到的顏色與字級畫出虛構的聊天文字；多行的也會另外給出每一行。`IM_HARD=1` 改畫網址、代碼與長相相近的字母，`IM_EMOJI=檔案` 在句子裡加表情符號 |
| `collect/android_tree.py` | 從 adb 連著的 Android 上的 LINE 收集（畫面樹 + 截圖），略過被東西蓋住或兩次截圖間變動的部分；不開有未讀訊息的聊天 |
| `collect/cut.py` | 不用模型切出一則訊息的每一行：泡泡是單一顏色，行與行之間是空白列；先去掉泡泡的邊框與圓角 |
| `collect/cut_lines.py` | 把好幾行的真實訊息切成一行一行的訓練資料，標籤由訊息已知的全文對回來 |
| `collect/screens.py` | 同樣的小塊，但從先前留下的畫面（截圖 + 畫面樹）切出；用模型讀確定只有一行的小塊來確認截圖與畫面樹對得上，對不上的整個畫面不用 |
| `collect/window_rows.py`、`align_rows.py`、`trim_edges.py` | LINE for Windows / Mac 的一列（一則訊息一句話）切成行：偵測模型找行、讀到的字對回已知的全文，兩端不確定的行不要 |
| `collect/line_emoji.py` | 標註裡括號中的名稱是 LINE 自己的表情還是打出來的字，由圖片判斷，寫進該資料夾的 `line_emoji.txt` |
| `collect/line_emoji_pictures.py` | 從標註裡有 LINE 表情的畫面片段切出那張小圖，給 `synth/make_added.py` 貼進合成的行（圖只留在本機，不發佈） |
| `synth/make_added.py` | 為加進字典的非表情字元畫合成的行（注音、顏文字的零件、花體字母等），以及貼上 LINE 表情小圖的行 |
| `train/widen.py`、`train/added_signs.txt` | 加進字典的字元，以及把已訓練模型的輸出層加寬成新字典的程式 |
| `collect/emoji_unlabelled.py` | 找出圖裡有表情符號、標註卻沒有的小塊（標註取自網頁文字時會這樣），寫進該資料夾的 `excluded.txt`；不刪資料 |
| `lists/make_lists.py`、`lists/build.sh` | 分成訓練與評分清單（PaddleOCR 格式），整個聊天一起保留；略過 `excluded.txt` 列出的小塊與含有模型字典沒有的字元的行；新加入的來源會自動保留一部分聊天不參與訓練，資料夾名稱後加 `:eval` 則整個只用來評分。`build.sh` 把這些步驟照同一個方式跑一遍 |
| `train/` | 訓練映像檔的 `Dockerfile` 與 `train.sh`（訓練、評分、匯出，用 PaddleOCR 自己的工具） |
| `eval/` | `messages.py` 量單行與整則訊息（上面的成績）；另有透過服務評分、依字元種類分析錯誤的；只印數字，不印聊天內容 |
| `serve/` | 上面那個 HTTP 服務 |

```bash
# 字型：把 Roboto-Regular.ttf 與 NotoSansCJK-Regular.ttc 放進 data/fonts
IM_FONTS=data/fonts python3 synth/make.py data/synth 20000
IM_FONTS=data/fonts IM_HARD=1 python3 synth/make.py data/synth_hard 20000
python3 lists/make_lists.py data/real data/synth,data/synth_hard data/lists      # data/real 是你自己收集的
docker build -t im-train train
# 預訓練權重：把 PP-OCRv6_small_rec_pretrained.pdparams（見 PaddleOCR 的模型列表）放到 work/
bash train/train.sh train 6 0.00005 128        # v1.1：六個 epoch、14 萬行，RTX 3090 約 45 分鐘
bash train/train.sh export /im/work/out/best_accuracy /im/work/infer
```

表情符號是選用的：把 Android 的 `NotoColorEmojiLegacy.ttf` 放進 `data/fonts`，把模型字典（`model/inference.yml` 的 `character_dict`）裡的表情符號寫成一個檔案，再以 `IM_EMOJI=那個檔案` 產生一份，資料夾一樣用逗號接在 `make_lists.py` 的第二個參數後面。

真實資料裡好幾行的訊息，用服務的映像檔切成行並評分：

```bash
docker run --rm -v "$PWD":/w -e PPOCR_REC_DIR=/w/model ppocrv6-line python /w/collect/cut_lines.py /w/data/real /w/data/real_cut
docker run --rm -v "$PWD":/w -e PPOCR_REC_DIR=/w/model ppocrv6-line python /w/eval/messages.py /w/data/lists/eval_real.jsonl /w/data /w/data/lists
```

只有合成資料也能跑：`make_lists.py` 的真實資料夾給一個只有空 `data.jsonl` 的資料夾即可。合成器需要 `/usr/share/dict/words`。

## 下一版：較大的字典與 LINE 表情的代表字元（尚未訓練）

以下是為下一版準備好的做法；已發佈的 v1.1 不受影響，仍是原本的字典。

* **字典加了 122 個字元**（共 18,830 個），列在 `train/added_signs.txt`，接在 PP-OCRv6 原字典的最後面，所以原有字元的編號不變。訓練時標註裡字典沒有的字元會被直接略過，等於教模型「看到也不要寫」，所以以前的版本讀不出它們。
  * 35 個表情符號：真實聊天畫面裡出現、原字典卻沒有的（例如 U+1F923、U+1F979、U+1F972、U+1F914）。
  * 1 個代表字元 U+FFFC（見下一點）。
  * 注音符號整組 37 個（U+3105–U+3129）與聲調 ˊ ˇ ˋ ˙ ˉ：原字典完全沒有注音，而台灣的聊天裡常見（「好ㄉ」「ㄏㄏ」）。
  * 另外 44 個在真實畫面裡出現過的字元：顏文字的零件（д、ฅ、՞、＾、｀ 等）、畫圖用的框線字元（︻╦╤）、當花體字用的數學字母（𝐘𝐞𝐥𝐨𝐰、ℂ𝕄𝕒𝕖𝕙𝕚𝕞𝕣𝕤𝕥𝕪，只有出現過的那幾個）、⋯、‼、［］、｡、韓文字母 ㅁㅋ、三個少見的漢字。
  * 沒有加的：U+2800（點字的空白，畫面上什麼都沒有，含它的行不用來訓練）；組合用的附加符號、零寬字元與膚色修飾符（本身不單獨顯示，標註裡有也只是被略過）。
* **這些新字元的合成資料**：`synth/make_added.py` 讓每個字元各當 250 行的主角（Android 的字型，另用 Mac 的 PingFang 畫了其中字型有的 57 個各 80 行），注音照聊天裡的寫法：一個字母代替一個字、同一個字母連打、拼出來帶聲調的音節。Windows 的微軟正黑體沒有用到（沒有可用的字型檔）。
* **LINE 表情的合成資料**：真實的行裡帶 U+FFFC 的只有約一百行，所以從收集到的畫面切出 65 張 LINE 表情的小圖（31 種，`collect/line_emoji_pictures.py`），貼進合成的行裡共 2,600 行。這些小圖來自私人聊天畫面，不發佈；種類不多，而且沒有顏色的表情切不出來，所以模型對沒看過的表情認得多少還不知道。
* **LINE 自己的表情（表情貼）讀成一個代表字元 U+FFFC**（OBJECT REPLACEMENT CHARACTER）。畫面上那是一張小圖，沒有對應的 Unicode 字元；Android 的畫面樹把它寫成括號裡的名稱（像 `(moon grin)`），Windows 與 Mac 給的就是 U+FFFC。模型不分辨是哪一個表情，一律輸出一個 U+FFFC。使用者真的打出來的括號文字不會被換掉：`collect/line_emoji.py` 用圖片判斷（讀得出那些字母的就是打的字）。
* **使用模型的程式要注意**：字典跟著模型放在 `model/inference.yml` 的 `character_dict` 裡，用 PaddleOCR 或本專案的服務載入就會自動用到新的，不需要改程式；若你自己另外放了一份字典檔，要換成新的。輸出裡的 U+FFFC 表示「這裡有一個 LINE 表情」，顯示時可以換成你想要的記號（例如 `[表情]`），也可以原樣保留；多數字型沒有它的字形，直接顯示可能是空白或方框。
* 從 v1.1 的權重接著訓練：`train/widen.py` 把輸出層加寬（原有的每一列留在原位，新字元從已認得的表情符號的平均開始，並且起始機率較低），所以加寬後、訓練前，模型讀的結果與 v1.1 完全相同。

```bash
bash lists/build.sh lists7 lists6                              # 清單；REAL、SYNTH、CHECK 見 build.sh 開頭
bash train/train.sh widen /im/work/v1.1 /im/work/v1.1-wide      # work/v1.1.pdparams 是 v1.1 的訓練權重
LISTS=lists7 FROM=/im/work/v1.1-wide OUT=out5 EVERY=1000 bash train/train.sh train 6 0.00005 128
LISTS=lists7 bash train/train.sh export /im/work/out5/best_accuracy /im/work/infer5
```

**評分改成照服務的讀法。** PaddleOCR 的訓練設定在評分時把每一行都壓進 320×48，長的行被壓扁；匯出的模型在使用時卻是照原本的長寬比讀。`train/train.sh` 現在評分時也照原本的長寬比、一次一行，所以數字就是使用者會得到的（`SQUEEZE=1` 可以換回舊的算法來對照）。同一個 v1.1、同一批留出來的行：Chrome 切行 77.6 % → 91.6 %，Windows 新收的 95.1 % → 97.6 %，全部留出的行 97.0 % → 98.3 %。上面各表的數字若是訓練時評的，是舊算法。

訓練本身仍照 PaddleOCR 的做法（行寬超過 320 就壓扁）。`SCALES='[[320,32],[320,48],[320,64],[640,48]]'` 可以多給長的行一個放得下的尺寸，程式跑得起來，但還沒有用它訓練過完整的模型，所以不是預設。

## 授權

Apache License 2.0。模型衍生自 [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) 的 PP-OCRv6_small_rec（Apache 2.0）。與 LINE 及其公司無關；LINE 是其所有者的商標。
