FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/srv/app HF_HOME=/cache OMP_NUM_THREADS=2 TOKENIZERS_PARALLELISM=false
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 tesseract-ocr tesseract-ocr-hin tesseract-ocr-spa tesseract-ocr-fra \
    && rm -rf /var/lib/apt/lists/* && useradd --create-home -u 10001 lens && mkdir /cache && chown lens:lens /cache
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir torch==2.6.0 --index-url https://download.pytorch.org/whl/cpu && pip install --no-cache-dir -r requirements.txt
COPY app app
COPY frontend/dist frontend/dist
COPY frontend/LICENSES.txt frontend/
COPY models models
USER lens
EXPOSE 8000
CMD ["python","-m","uvicorn","service:api","--host","0.0.0.0","--port","8000"]
