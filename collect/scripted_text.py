"""Messages to have the LINE app itself draw: made up here, so their labels are certain and
nothing in them comes from anybody's chat.

    python collect/scripted_text.py --dict model/inference.yml --added train/added_signs.txt \
        [--drawn drawn.txt] [--count 3000] [--seed 1] > messages.txt

One message per line; a line break inside a message is written as the two characters \\n.
`--drawn` names a file of the added characters the device's fonts can draw (one per line): the
others are left out, since a character drawn as an empty box would have a wrong label.

The sentences are put together from the word lists below, which were written for this file.
The single characters come from the frequently used part of Big5 (A440 to C67E), a public
standard. Every character of a message is in the dictionary or among the added ones.
"""

import argparse
import random
import re

WHO = "我 你 他 她 我們 你們 他們 大家 老闆 同學 老師 媽媽 爸爸 弟弟 妹妹 朋友 鄰居 店員 司機 醫生 客人 小明 小華 阿姨 叔叔".split()
WHEN = "今天 明天 昨天 後天 早上 中午 下午 晚上 剛剛 等一下 週末 下週 上個月 明年 最近 現在 半夜 平常 每天 有時候".split()
WHERE = "公司 學校 家裡 車站 公園 超市 餐廳 圖書館 醫院 機場 咖啡店 夜市 海邊 山上 辦公室 教室 捷運站 巷口 樓下 對面".split()
DO = "吃飯 開會 上課 運動 買東西 看電影 寫作業 打掃 散步 睡覺 煮菜 洗衣服 等公車 排隊 聊天 加班 請假 搬家 旅行 拍照 練習 複習 討論 整理 修理".split()
THING = "便當 咖啡 雨傘 手機 鑰匙 錢包 報告 作業 禮物 蛋糕 水果 車票 發票 筆電 眼鏡 外套 行李 照片 地圖 名單 資料 檔案 密碼 帳單 收據".split()
HOW = "很好 不錯 太貴 很近 有點遠 很累 好吃 好看 太晚 來不及 沒問題 很方便 不確定 很忙 很熱 很冷 很重要 很簡單 有點難 差不多".split()
END = ["", "", "", "。", "。", "！", "？", "～", "喔", "啦", "吧", "嗎？", "呢？", "耶！", "了。", "...", "…", "!", "?", "~"]
LINK = "然後 所以 但是 因為 如果 不過 而且 還是 或是 結果 順便 另外".split()
LATIN = "ok OK yes no hello thanks sorry please meeting report file photo plan today later check done update link test demo".split()
KAOMOJI = ["^_^", "T_T", ">_<", "XD", "QQ", "orz", ":)", ":(", ";)", ":D", ":P", "= =", "-_-", "^^", "o_o", "@@", "(>_<)", "(^_^)", "(T_T)", "m(_ _)m", "\\(^o^)/", "(=_=)", "(-_-;)", "(^^)", "OTZ"]
EMOJI = "😀 😁 😂 😃 😄 😅 😆 😉 😊 😋 😎 😍 😘 😐 😑 😒 😓 😔 😕 😖 😘 😜 😝 😞 😠 😡 😢 😣 😤 😥 😨 😩 😪 😫 😭 😰 😱 😲 😳 😴 😵 😷 🙂 🙃 🙄 🙏 👍 👎 👌 👏 👋 💪 🙌 ✌ ❤ 💔 💕 💯 🔥 ✨ 🎉 🎂 🎁 🌟 ⭐ ☀ ☔ ⚡ 🍀 🌸 🍎 🍕 🍜 ☕ 🍺 🚗 🚌 ✈ 🏠 📷 📱 💻 📝 📌 ⏰ 💤 ❗ ❓ ✅ ❌".split()
MARKS_WIDE = list("，。！？、；：「」『』（）…～—")
MARKS_NARROW = list(",.!?;:()\"'-~/@#%&*+=<>[]_")
TONES = list("ˊˇˋ˙")
BOPOMOFO = [chr(c) for c in range(0x3105, 0x312A)]


def big5_common():
    out = []
    for hi in range(0xA4, 0xC7):
        for lo in list(range(0x40, 0x7F)) + list(range(0xA1, 0xFF)):
            if (hi, lo) > (0xC6, 0x7E):
                continue
            try:
                out.append(bytes([hi, lo]).decode("big5"))
            except UnicodeDecodeError:
                pass
    return out


def dictionary(path):
    text = open(path, encoding="utf-8").read()
    text = text[text.index("character_dict"):]
    chars = set()
    for item in re.findall(r"^\s*- (.*)$", text, re.M):
        item = item.strip()
        if len(item) >= 2 and item[0] == item[-1] and item[0] in "'\"":
            item = item[1:-1].replace("''", "'") if item[0] == "'" else item[1:-1].replace('\\"', '"').replace("\\\\", "\\")
        if len(item) == 1:
            chars.add(item)
    return chars


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dict", required=True)
    ap.add_argument("--added", required=True)
    ap.add_argument("--drawn")
    ap.add_argument("--count", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    r = random.Random(a.seed)

    known = dictionary(a.dict)
    added = [l.rstrip("\n") for l in open(a.added, encoding="utf-8") if l.rstrip("\n")]
    if a.drawn:
        drawn = {l.rstrip("\n") for l in open(a.drawn, encoding="utf-8")}
        added = [c for c in added if c in drawn]
    allowed = known | set(added) | {" ", "\n", "\ufe0f"}
    common = [c for c in big5_common() if c in known]
    emoji = [e for e in EMOJI if e in allowed]
    added_emoji = [c for c in added if ord(c) >= 0x1F000]
    added_bopomofo = [c for c in added if c in BOPOMOFO or c in TONES or c == "ˉ"]
    added_other = [c for c in added if c not in added_emoji and c not in added_bopomofo and c != "\ufffc"]

    def sentence():
        kind = r.randrange(9)
        if kind == 0:
            s = f"{r.choice(WHO)}{r.choice(WHEN)}要去{r.choice(WHERE)}{r.choice(DO)}"
        elif kind == 1:
            s = f"{r.choice(WHEN)}{r.choice(WHERE)}的{r.choice(THING)}{r.choice(HOW)}"
        elif kind == 2:
            s = f"{r.choice(WHO)}的{r.choice(THING)}放在{r.choice(WHERE)}"
        elif kind == 3:
            s = f"{r.choice(WHEN)}{r.choice(HOW)}，{r.choice(LINK)}{r.choice(WHO)}先{r.choice(DO)}"
        elif kind == 4:
            s = f"記得帶{r.choice(THING)}跟{r.choice(THING)}"
        elif kind == 5:
            s = f"{r.choice(WHO)}說{r.choice(WHERE)}{r.choice(HOW)}"
        elif kind == 6:
            s = f"{r.choice(LATIN)} {r.choice(WHO)}{r.choice(WHEN)}{r.choice(DO)}"
        elif kind == 7:
            s = f"{r.choice(WHEN)}{r.randint(1, 12)}點{r.choice(['', '半', str(r.randint(1, 59)) + '分'])}在{r.choice(WHERE)}集合"
        else:
            s = f"{r.choice(THING)}{r.randint(1, 999)}元 {r.choice(HOW)}"
        return s + r.choice(END)

    def number():
        kind = r.randrange(8)
        if kind == 0:
            return f"{r.randint(0, 23):02d}:{r.randint(0, 59):02d}"
        if kind == 1:
            return f"{r.randint(2019, 2031)}/{r.randint(1, 12)}/{r.randint(1, 28)}"
        if kind == 2:
            return f"NT${r.randint(1, 99999):,}"
        if kind == 3:
            return f"09{r.randint(0, 99):02d}-{r.randint(0, 999):03d}-{r.randint(0, 999):03d}"
        if kind == 4:
            return f"https://example.com/{r.choice(LATIN)}/{r.randint(1, 9999)}?id={r.randint(10, 99)}"
        if kind == 5:
            return f"{r.choice(LATIN)}{r.randint(1, 99)}@example.org"
        if kind == 6:
            return f"{r.randint(1, 100)}% / {r.uniform(0, 100):.1f} kg / {r.randint(1, 300)} cm"
        return f"第{r.randint(1, 30)}頁 共{r.randint(31, 400)}頁 #{r.randint(1, 9999)}"

    def scattered(n):
        s = ""
        for i in range(n):
            s += r.choice(common)
            if i < n - 1 and r.random() < 0.12:
                s += r.choice(MARKS_WIDE + MARKS_NARROW[:6])
        return s

    def bopomofo():
        kind = r.randrange(4)
        syllable = lambda: "".join(r.choice(BOPOMOFO) for _ in range(r.randint(1, 3))) + r.choice(TONES + ["", ""])
        if kind == 0:
            return f"{r.choice(WHO)}{r.choice(BOPOMOFO)}{r.choice(HOW)}{r.choice(END)}"
        if kind == 1:
            return " ".join(syllable() for _ in range(r.randint(2, 6)))
        if kind == 2:
            return f"好{r.choice(BOPOMOFO)} 是{r.choice(BOPOMOFO)} 對{r.choice(BOPOMOFO)}{r.choice(END)}"
        return sentence() + " " + syllable()

    def with_emoji():
        kind = r.randrange(4)
        pool = emoji + added_emoji * 2
        if kind == 0:
            return "".join(r.choice(pool) for _ in range(r.randint(1, 8)))
        if kind == 1:
            return sentence() + "".join(r.choice(pool) for _ in range(r.randint(1, 3)))
        if kind == 2:
            return r.choice(pool) + sentence()
        s = sentence()
        at = r.randint(1, len(s) - 1)
        return s[:at] + r.choice(pool) + s[at:]

    plan = [
        (0.36, sentence),
        (0.13, lambda: "".join(sentence() + r.choice(["", " ", "，"]) for _ in range(r.randint(3, 9)))),
        (0.10, lambda: r.choice([r.choice(common), r.choice(common) + r.choice(common), r.choice(LATIN), r.choice(emoji), r.choice(["好", "嗯", "喔", "是", "不", "?", "!", "OK", "恩恩", "哈哈", "謝謝", "晚安", "早安"])])),
        (0.10, lambda: scattered(r.randint(6, 22))),
        (0.09, with_emoji),
        (0.07, bopomofo),
        (0.05, number),
        (0.035, lambda: r.choice(KAOMOJI) if r.random() < 0.4 else sentence() + " " + r.choice(KAOMOJI)),
        (0.02, lambda: "\n".join(sentence() for _ in range(r.randint(2, 4)))),
    ]
    rest = 1 - sum(p for p, _ in plan)
    plan.append((rest, lambda: sentence() + r.choice(added_other) if added_other and r.random() < 0.5 else (r.choice(added_other) if added_other else "") + sentence()))

    out, seen = [], set()

    def take(message):
        message = message.strip()
        if not message or message in seen or len(message) > 190:
            return False
        if any(c not in allowed for c in message):
            return False
        seen.add(message)
        out.append(message)
        return True

    # Every added character often enough, whatever chance does.
    for c in added_emoji:
        for _ in range(8):
            take(r.choice([c * r.randint(1, 3), sentence() + c, c + sentence(), sentence() + c + r.choice(emoji)]))
    for c in added_bopomofo:
        for _ in range(8):
            take(r.choice([f"{r.choice(WHO)}{c}{r.choice(HOW)}", f"{c}{r.choice(TONES)} {c} {sentence()}", f"好{c}～", sentence() + " " + c + r.choice(BOPOMOFO)]))
    for c in added_other:
        for _ in range(6):
            take(r.choice([sentence() + c, c + " " + sentence(), f"{r.choice(THING)} {c} {r.choice(THING)}", c + c + " " + r.choice(LATIN)]))
    tries = 0
    while len(out) < a.count and tries < a.count * 50:
        tries += 1
        x = r.random()
        for p, make in plan:
            x -= p
            if x <= 0:
                take(make())
                break
    r.shuffle(out)
    for message in out[: a.count]:
        print(message.replace("\n", "\\n"))


if __name__ == "__main__":
    main()
