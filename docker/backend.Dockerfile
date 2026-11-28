FROM python:3.12-slim-bookworm@sha256:935c3c5b12357a7e10caa9c1e6ca5692344d97cf229832ef584be2cec9fc03df
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
ENV MARKET_CONTRACT_ROOT=/opt/northstar/contracts/v1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgdal32 libgeos-c1v5 && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt /tmp/requirements.txt
RUN python -m pip install --no-cache-dir -r /tmp/requirements.txt
COPY backend/ /app/
COPY contracts/v1/ /opt/northstar/contracts/v1/
COPY contracts/sql_ready/ /opt/northstar/contracts/sql_ready/
EXPOSE 8000
# Compose overrides command for migrate and api
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
