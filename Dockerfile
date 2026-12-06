FROM node:24-slim AS ui
WORKDIR /ui
COPY frontend/public-ui/package.json frontend/public-ui/package-lock.json ./
RUN npm ci
COPY frontend/public-ui/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY backend/requirements.txt /tmp/backend-requirements.txt
RUN pip install --no-cache-dir -r /tmp/backend-requirements.txt
COPY backend/ backend/
COPY --from=ui /ui/dist/ frontend/public-ui/dist/
COPY run_hosted.py .
CMD ["python", "run_hosted.py"]
