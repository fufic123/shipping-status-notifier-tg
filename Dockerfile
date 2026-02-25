FROM python:3.12-slim

WORKDIR /app

# Install dependencies first (cache layer)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source
COPY app/      ./app/
COPY tests/    ./tests/
COPY pytest.ini .

# Data directory for SQLite
RUN mkdir -p data

CMD ["python", "-m", "app.main"]
