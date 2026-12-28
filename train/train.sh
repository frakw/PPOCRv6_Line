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
set -e
cd "$(dirname "$0")/.."
mkdir -p work
R="docker run --rm --gpus all --shm-size 8g -v $PWD:/im -w /PaddleOCR im-train"
D=/im/data; W=/im/work; C=$W/rec.yml
# PaddleOCR's configuration with the longest line changed: written anew each time, used by all three
$R bash -c "sed 's/\\(max_text_length:.*\\)25\$/\\1${LONGEST:-40}/' configs/rec/PP-OCRv6/PP-OCRv6_small_rec.yml > $C"
DATA="Train.dataset.data_dir=$D/ Train.dataset.label_file_list=[$D/${LISTS:-lists}/train_list.txt] Eval.dataset.data_dir=$D/ Eval.dataset.label_file_list=[$D/${LISTS:-lists}/${VAL:-val_list.txt}]"
case $1 in
 eval) $R python3 tools/eval.py -c $C -o Global.pretrained_model=$2 Global.distributed=false $DATA ;;
 train) $R python3 tools/train.py -c $C -o Global.pretrained_model=$W/PP-OCRv6_small_rec_pretrained Global.save_model_dir=$W/${OUT:-out} Global.epoch_num=$2 Global.distributed=false Global.eval_batch_step=[0,${EVERY:-500}] Global.save_epoch_step=100 Optimizer.lr.learning_rate=$3 Optimizer.lr.warmup_epoch=1 Train.loader.batch_size_per_card=$4 Train.sampler.first_bs=$4 $DATA ;;
 export) $R python3 tools/export_model.py -c $C -o Global.pretrained_model=$2 Global.save_inference_dir=$3 ;;
 *) sed -n 2,11p "$0" ;;
esac
