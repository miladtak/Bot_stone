FROM python:3.9-slim
COPY . /app
WORKDIR /app
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir -r requirements-bot.txt \
    && pip install --no-cache-dir --no-deps .
CMD ["rocks_deploy_bot"]