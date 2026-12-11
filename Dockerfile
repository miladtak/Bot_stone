FROM python:3.9-slim
COPY . /app
WORKDIR /app
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir -r requirements-bot.txt
CMD ["python", "-c", "from rocks_classifier.bot import deploy_bot; deploy_bot()"]