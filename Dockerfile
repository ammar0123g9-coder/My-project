FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirement.txt .
RUN pip install --no-cache-dir -r requirement.txt

COPY . .

RUN useradd --create-home appuser \
    && mkdir -p /app/archive /app/tmp_downloads \
    && chown -R appuser /app
USER appuser

ENTRYPOINT ["python"]
CMD ["cli.py", "self-test"]
