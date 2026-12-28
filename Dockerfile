FROM python:3.13-slim

WORKDIR /app

# Show messages at once instead of holding them back.
ENV PYTHONUNBUFFERED=1

# Packages change less often than code, so Docker can reuse this step.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app app
COPY corpus corpus
COPY evaluation evaluation
COPY tests tests

CMD ["python", "-m", "app.start"]