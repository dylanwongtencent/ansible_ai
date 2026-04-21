FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml README.md aifabric.yaml /app/
COPY src /app/src
COPY collection /app/collection
COPY examples /app/examples
COPY deploy /app/deploy
COPY docs /app/docs

RUN pip install --no-cache-dir .

EXPOSE 8000

CMD ["ansible-ai-fabric", "api", "--host", "0.0.0.0", "--port", "8000"]
