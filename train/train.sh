#!/bin/bash
# Runs a PaddleOCR tool in the training image on the lists of this project. `data/` holds the
# pieces and the lists, `work/` what training writes. Fine-tuning starts from the pretrained
# weights of PP-OCRv6_small_rec (see PaddleOCR's list of models): put them at
# work/PP-OCRv6_small_rec_pretrained.pdparams first.
#   train.sh train <epochs> <rate> <batch>       e.g. train 5 0.00005 128
#   train.sh eval <weights without .pdparams>    on VAL (default val_list.txt)
#   train.sh export <weights> <out folder>       the model as the service loads it
# LISTS names the folder of lists under data/ (default lists); OUT where training writes
# under work/ (default out); EVERY how many steps lie between two evaluations (default 500);
# LONGEST the longest line in characters (default 40; PaddleOCR's own is 25, and a line of
# an address is longer). Give make_lists.py the same number.
#   train.sh widen <weights> <out weights>       a model trained with PaddleOCR's own dictionary
#                                                made ready for the one with characters added
# ADDED names the characters added to PaddleOCR's dictionary, one to a line, in the order they
# were added (default train/added_signs.txt; `ADDED=` for PaddleOCR's own dictionary, which
# v1.0 and v1.1 have). The model exported carries its dictionary in inference.yml.
# SCALES names the sizes training draws its lines at, as [[width,height],...] (default PaddleOCR's
# [[320,32],[320,48],[320,64]]). A line keeps its shape up to the width and is squeezed beyond,
# so a line of more than about seven characters of Chinese is trained on squeezed; adding
# [640,48] gives long lines a size they fit (a batch of it holds half as many lines). Not the
# default: no model has been trained with it here yet.
# FROM names the weights training starts from (default the pretrained ones; with ADDED set,
# weights of the old dictionary must go through `widen` first). TRAIN names the list trained
# on (default train_list.txt).
set -e
cd "$(dirname "$0")/.."
mkdir -p work
# (data/, work/ and the folders in data/ may be links to another disk: the container gets them
# by where they really are)
LINKS=$(for f in data/*; do [ -L "$f" ] && printf -- '-v %s:/im/%s ' "$(realpath "$f")" "$f"; done; true)
R="docker run --rm --gpus all --shm-size 8g -v $PWD:/im -v $(realpath data):/im/data -v $(realpath work):/im/work $LINKS -w /PaddleOCR im-train"
D=/im/data; W=/im/work; C=$W/rec.yml
# PaddleOCR's configuration with the longest line changed: written anew each time, used by all three
ADDED=${ADDED-train/added_signs.txt}; OWN=ppocr/utils/dict/ppocrv6_dict.txt
# the dictionary: PaddleOCR's own with the added characters at its end
$R bash -c "sed 's/\\(max_text_length:.*\\)25\$/\\1${LONGEST:-40}/' configs/rec/PP-OCRv6/PP-OCRv6_small_rec.yml > $C; cat $OWN ${ADDED:+/im/$ADDED} > $W/dict.txt"
# Judging reads a line the way the service does: as wide as it is at 48 high, one line at a time.
# PaddleOCR's own way squeezes every line into 320 wide, which a long line does not survive and
# no reader of the exported model does (SQUEEZE=1 for that way, to compare with older numbers).
[ -n "$SQUEEZE" ] || $R sed -i -e 's/^\( *\)image_shape: \[3, 48, 320\]$/&\n\1eval_mode: true/' -e 's/batch_size_per_card: 128$/batch_size_per_card: 1/' $C
DICT="Global.character_dict_path=$W/dict.txt"
DATA="$DICT Train.dataset.data_dir=$D/ Train.dataset.label_file_list=[$D/${LISTS:-lists}/${TRAIN:-train_list.txt}] Eval.dataset.data_dir=$D/ Eval.dataset.label_file_list=[$D/${LISTS:-lists}/${VAL:-val_list.txt}]"
case $1 in
 eval) $R python3 tools/eval.py -c $C -o Global.pretrained_model=$2 Global.distributed=false $DATA ;;
 train) $R python3 tools/train.py -c $C -o Global.pretrained_model=${FROM:-$W/PP-OCRv6_small_rec_pretrained} Global.save_model_dir=$W/${OUT:-out} Global.epoch_num=$2 Global.distributed=false Global.eval_batch_step=[0,${EVERY:-500}] Global.save_epoch_step=100 Optimizer.lr.learning_rate=$3 Optimizer.lr.warmup_epoch=1 Train.loader.batch_size_per_card=$4 Train.sampler.first_bs=$4 ${SCALES:+Train.sampler.scales=$SCALES} $DATA ;;
 export) $R python3 tools/export_model.py -c $C -o $DICT Global.pretrained_model=$2 Global.save_inference_dir=$3 ;;
 widen) $R python3 /im/train/widen.py $OWN $W/dict.txt $2 $3 ;;
 *) sed -n 2,20p "$0" ;;
esac
