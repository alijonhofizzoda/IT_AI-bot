# Host the existing Telegram polling bot; this is not the code execution sandbox.
FROM python:3.13-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN useradd --create-home --uid 10001 itai
COPY bot.py config.py languages.py ./
COPY services/ services/
COPY handlers/ handlers/
COPY database/ database/
COPY data/tasks.json data/tasks.json
USER itai
CMD ["python", "bot.py"]
