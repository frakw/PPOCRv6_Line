# What fine-tuning PP-OCRv6 needs: PaddlePaddle for an NVIDIA card and PaddleOCR's training tools.
FROM python:3.12-slim
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends git wget libgl1 libglib2.0-0 libgomp1 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir paddlepaddle-gpu==3.3.1 -i https://www.paddlepaddle.org.cn/packages/stable/cu118/
RUN git clone --depth 1 https://github.com/PaddlePaddle/PaddleOCR.git /PaddleOCR && pip install --no-cache-dir -r /PaddleOCR/requirements.txt
WORKDIR /PaddleOCR
