# Build dependencies separately so requirements changes invalidate only this layer.
FROM python:3.13.5-slim AS dependencies
WORKDIR /install
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir --prefix=/python -r requirements.txt

# Keep the runtime small and run the API without root privileges.
FROM python:3.13.5-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PATH="/usr/local/bin:$PATH"
WORKDIR /app/backend
COPY --from=dependencies /python /usr/local
COPY backend/ ./
RUN mkdir -p /app/uploads && chown -R 10001:10001 /app
USER 10001:10001
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
