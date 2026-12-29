#!/bin/bash
# Builds the lists a training round starts from, out of the folders of pieces under data/, the
# same way each time. Run from the project's folder; nothing is trained here.
#   lists/build.sh <out folder under data/, e.g. lists5> [folder of the lists before, e.g. lists4]
# With the lists before, the chats held back then stay held back (their held.txt is taken over),
# so that the numbers of two rounds are judged by the same chats; a source added since gets
# chats of its own held back.
#
#   REAL    the folders of real pieces, with commas between; `:eval` after a name holds the
#           whole folder back as something to judge by only
#   SYNTH   the folders of drawn lines
#   CHECK   the folders whose labels come from the text of a page and so lack the emoji the
#           page draws as pictures: collect/emoji_unlabelled.py marks the pieces that show one
#           (needs the image of the service, `docker build -t ppocrv6-line serve`)
#   LONGEST the longest line in characters (default 40; give train.sh the same)
#   ADDED   the characters added to the model's dictionary (default train/added_signs.txt);
#           lines with a character that is neither in the dictionary nor among these are left out
#   ALLOWED the characters known to be left out of the dictionary (default lists/outside_allowed.txt);
#           a line lost to any other character fails the build (lists/check.py, the gate at the end)
#   LINE_EMOJI  `sign` (default): each of LINE's own emoji is written as U+FFFC in the label,
#           told from typed brackets by collect/line_emoji.py; `out`: such lines are left out
#
# How the folders of pieces are made (each prints numbers only):
#   collect/android_tree.py   pieces from LINE on an Android, while it is read
#   collect/screens.py        the same pieces from screens kept earlier (picture + tree)
#   collect/cut_lines.py      messages of several lines cut into lines        -> <folder>_cut
#   collect/line_emoji.py     which names in brackets are LINE's own emoji    -> line_emoji.txt
#   collect/window_rows.py    rows of LINE for Windows from screens kept earlier
#   collect/align_rows.py     rows cut into lines, then collect/trim_edges.py keeps the lines
#                             with sure ends                                  -> <folder>_sure
#   synth/make.py             drawn lines
set -e
cd "$(dirname "$0")/.."
OUT=data/${1:?the out folder under data/}; PREV=${2:+data/$2}
REAL=${REAL:-data/real,data/real_cut}
SYNTH=${SYNTH:-data/synth}
for folder in ${CHECK//,/ }; do [ -d "$folder" ] || { echo "no folder $folder"; exit 1; }; done
if [ -n "$CHECK" ]; then
  # (data/ and the folders in it may be links to another disk: the container gets them by
  # where they really are)
  LINKS=$(for f in data/*; do [ -L "$f" ] && printf -- '-v %s:/w/%s ' "$(realpath "$f")" "$f"; done; true)
  docker run --rm -v "$PWD":/w -v "$(realpath data)":/w/data $LINKS -w /w --entrypoint bash ppocrv6-line -c \
    "python collect/emoji_unlabelled.py ${CHECK//,/ } && chown $(id -u):$(id -g) $(for f in ${CHECK//,/ }; do printf '%s/excluded.txt ' "$f"; done)" 2>&1 | grep -v '^\['
fi
mkdir -p "$OUT"
if [ -n "$PREV" ] && [ ! -e "$OUT/held.txt" ]; then cp "$PREV/held.txt" "$OUT/held.txt"; fi
DICT=${DICT-model/inference.yml} ADDED=${ADDED-train/added_signs.txt} LINE_EMOJI=${LINE_EMOJI:-sign} python3 lists/make_lists.py "$REAL" "$SYNTH" "$OUT" "${LONGEST:-40}"
wc -l "$OUT"/*.txt | sed "s#$OUT/##"
# the gate: the build fails here, with counts, where the labels do (lists/check.py)
DICT=${DICT-model/inference.yml} ADDED=${ADDED-train/added_signs.txt} python3 lists/check.py "$OUT"
