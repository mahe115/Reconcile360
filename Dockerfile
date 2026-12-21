FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY src/ src/
COPY config/rules.csv config/
COPY upstream/working/src/recon/ upstream/working/src/recon/
COPY THIRD_PARTY_NOTICES.md .
ENV R360_SQLITE=/app/data/fixture.db PYTHONDONTWRITEBYTECODE=1
RUN mkdir /app/data && chown 10001:10001 /app/data
USER 10001:10001
HEALTHCHECK --interval=5s --timeout=4s --start-period=10s --retries=6 \
    CMD ["python","-c","from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/health',timeout=3).read()"]
CMD ["sh","-c","python -m src.pipeline dev && exec python -m uvicorn src.api:app --host 0.0.0.0 --port 8000"]
