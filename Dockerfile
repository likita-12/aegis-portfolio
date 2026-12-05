
FROM python:3.11.11-slim

WORKDIR /app

COPY requirements.txt .
COPY pyproject.toml .

RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir -e .

COPY src ./src
COPY tests ./tests
COPY run_simulation.py .

RUN mkdir -p data/results

CMD ["python", "run_simulation.py"]
