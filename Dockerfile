FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY . .
ENV R360_SQLITE=/app/data/fixture.db
RUN mkdir -p data && python -m src.pipeline dev
CMD ["python","-m","uvicorn","src.api:app","--host","0.0.0.0","--port","8000"]
