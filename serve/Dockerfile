# PPOCRv6_Line as a local service that reads pieces of chat screens.
#
#   docker build -t ppocrv6-line serve
#   docker run -d --name ppocrv6-line -p 127.0.0.1:8096:8080 \
#       -v "$PWD/model":/model -e PPOCR_REC_DIR=/model \
#       -v ppocr-models:/root/.paddlex ppocrv6-line
#
# The detection model (which finds the lines of a text of several lines) is the stock one of
# PP-OCRv6; it is fetched from PaddlePaddle's model hosting when the service first starts and
# kept in the volume. Without PPOCR_REC_DIR the stock recognition model is used too.
FROM python:3.12-slim
RUN apt-get update -qq \
    && apt-get install -y -qq --no-install-recommends libgl1 libglib2.0-0 libgomp1 \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir paddlepaddle==3.3.1 paddleocr==3.8.0
ENV PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK=True
COPY server.py /srv/server.py
EXPOSE 8080
CMD ["python", "/srv/server.py"]
