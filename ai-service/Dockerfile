# syntax=docker/dockerfile:1
FROM python:3.11-slim

# Thiết lập biến môi trường
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DEBIAN_FRONTEND=noninteractive

WORKDIR /app

# Cài đặt các gói hệ thống: Tesseract OCR (kèm tiếng Việt) và Poppler
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    tesseract-ocr-vie \
    poppler-utils \
    libgl1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Cài đặt thư viện Python (Ưu tiên PyTorch CPU nhẹ ~180MB thay vì tải CUDA ~3GB)
# requirements.lock.txt pins every package to the versions tested together
# (OWASP LLM03 supply chain); torch comes from the CPU index at a pinned version.
COPY requirements.txt requirements.lock.txt ./
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir -r requirements.txt -c requirements.lock.txt

# Claude for the LLM fallback chain (app/llm_anthropic.py). A layer of its own,
# after the heavy ones above, so adding it does not re-download torch. The
# optional extra CA (certs/README.md) lets pip through TLS-inspecting proxies.
RUN --mount=type=secret,id=extra_ca,required=false     if [ -s /run/secrets/extra_ca ]; then       cat "$(python -m certifi)" /run/secrets/extra_ca > /tmp/ca.pem && export PIP_CERT=/tmp/ca.pem;     fi;     pip install --no-cache-dir "anthropic>=2.12,<3" -c requirements.lock.txt && rm -f /tmp/ca.pem

# Sao chép mã nguồn ứng dụng
COPY . .

EXPOSE 8001

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
