# Adapt and test in F0. Python runtime/dependencies must match actual project.
FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
COPY backend/ /app/
EXPOSE 8000
# Compose overrides command for migrate and api
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
