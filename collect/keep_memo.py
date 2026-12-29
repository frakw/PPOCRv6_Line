"""Has LINE for Android draw text we choose, in Keep Memo (the chat with oneself, which nobody
else sees), and keeps the screens: lines of text drawn by the app itself, whose labels are
known exactly and which hold nothing of anybody's chats.

    python collect/keep_memo.py drawn train/added_signs.txt > drawn.txt
        which of these characters the Android's fonts can draw (the others would be boxes)
    python collect/scripted_text.py --dict model/inference.yml --added train/added_signs.txt \\
        --drawn drawn.txt > messages.txt
    python collect/keep_memo.py send messages.txt [--pause 150]
        types and sends each line as one message (\\n in a line is a line break in the message)
    python collect/keep_memo.py capture <folder> <name>
        goes back through the chat from where it stands and keeps every screen as
        <folder>/<name><number>n.png and .xml, the form collect/screens.py reads

Open Keep Memo in LINE by hand first. Every message is sent, and every screen kept, only
after the open chat was seen to be Keep Memo (its sign in the header and its title, `--title`
where LINE is in another language): in any other chat the programs stop and do nothing.
Text is put into the field through Android's accessibility interface, which carries Chinese
and emoji where `adb shell input text` does not; no keyboard or app is installed. The work
is done by keep.dex (collect/keep_memo_helper/build.sh), run on the device by `app_process`.

    ADB   the adb to use, with its arguments (default "adb"), e.g. "adb -s emulator-5554"
"""

import argparse
import base64
import collections
import os
import shlex
import subprocess
import sys
import threading

ADB = shlex.split(os.environ.get("ADB", "adb"))
HERE = os.path.dirname(os.path.abspath(__file__))
DEX = "/data/local/tmp/keep.dex"


def adb(*arguments, **more):
    return subprocess.run(ADB + list(arguments), capture_output=True, **more)


def push():
    dex = os.path.join(HERE, "keep_memo_helper", "keep.dex")
    if not os.path.exists(dex):
        sys.exit("no keep.dex: run collect/keep_memo_helper/build.sh first")
    # through its input, so that an adb inside a container gets the file too
    with open(dex, "rb") as file:
        subprocess.run(ADB + ["shell", f"cat > {DEX}"], stdin=file, check=True)


def on_device(program, *arguments):
    line = f"CLASSPATH={DEX} app_process / keep.{program} " + " ".join(shlex.quote(a) for a in arguments)
    return subprocess.Popen(ADB + ["shell", line], stdin=subprocess.PIPE, stdout=subprocess.PIPE)


def lines_in(process, lines):
    data = "".join(base64.b64encode(l.encode("utf-8")).decode() + "\n" for l in lines).encode()

    def feed():
        process.stdin.write(data)
        process.stdin.close()

    threading.Thread(target=feed, daemon=True).start()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    d = sub.add_parser("drawn")
    d.add_argument("characters")
    s = sub.add_parser("send")
    s.add_argument("messages")
    s.add_argument("--pause", type=int, default=150, help="milliseconds between two messages")
    c = sub.add_parser("capture")
    c.add_argument("folder")
    c.add_argument("name")
    c.add_argument("--most", type=int, default=100000, help="stop after this many screens")
    for p in (s, c):
        p.add_argument("--title", default="Keep Memo")
    a = ap.parse_args()
    push()

    if a.what == "drawn":
        signs = [l.rstrip("\n") for l in open(a.characters, encoding="utf-8") if l.rstrip("\n")]
        p = on_device("Glyphs")
        lines_in(p, signs)
        told = p.stdout.read().decode().strip().split("\n")[-1]
        if len(told) != len(signs):
            sys.exit("the device did not answer for every character")
        sys.stdout.write("".join(s + "\n" for s, t in zip(signs, told) if t == "1"))
        print(f"{told.count('1')} of {len(signs)} are drawn", file=sys.stderr)

    elif a.what == "send":
        messages = [l.rstrip("\n").replace("\\n", "\n") for l in open(a.messages, encoding="utf-8") if l.strip()]
        p = on_device("Sender", a.title, str(a.pause))
        lines_in(p, messages)
        count = collections.Counter()
        # what became of each message, by its number: to go on after a stop
        with open(a.messages + ".sent", "w") as log:
            for line in p.stdout:
                line = line.decode("utf-8", "replace").strip()
                if line:
                    log.write(line + "\n")
                    log.flush()
                    count[" ".join(line.split()[1:])] += 1
        print(len(messages), "messages")
        for outcome, n in count.most_common():
            print(f"{n:7d}  {outcome}")

    else:
        there = "/data/local/tmp/keep_screens"
        adb("shell", f"rm -rf {there}")
        p = on_device("Capture", there, a.name, a.title, str(a.most))
        p.stdin.close()
        for line in p.stdout:
            print(line.decode("utf-8", "replace").strip())
        os.makedirs(a.folder, exist_ok=True)
        tar = subprocess.Popen(ADB + ["exec-out", f"tar -c -C {there} ."], stdout=subprocess.PIPE)
        subprocess.run(["tar", "-x", "-C", a.folder], stdin=tar.stdout, check=True)
        adb("shell", f"rm -rf {there}")
        print(sum(n.endswith(".png") and n.startswith(a.name) for n in os.listdir(a.folder)), "screens in", a.folder)


if __name__ == "__main__":
    main()
