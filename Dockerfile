# Builds the pages, then runs the backend, which serves them too.
FROM node:22-slim AS pages
WORKDIR /site
COPY package.json package-lock.json ./
RUN npm ci
COPY index.html vite.config.js ./
COPY src ./src
RUN npm run build

FROM python:3.11-slim
WORKDIR /site/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY --from=pages /site/dist /site/dist
RUN useradd --no-create-home site
USER site
# The host handles https and passes requests on, so trust what it says about them.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
