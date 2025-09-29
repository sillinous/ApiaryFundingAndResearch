FROM python:3.11-slim AS base
ENV PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY agents ./agents
COPY config ./config
COPY data ./data
COPY scripts ./scripts
COPY perplexity.md README.md AGENTS.md ./
COPY docs ./docs

ENV APP_DATABASE_URL=sqlite:////app/data/bee_research_insights.sqlite

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
