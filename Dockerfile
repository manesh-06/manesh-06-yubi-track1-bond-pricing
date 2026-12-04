FROM node:22.23.4-bookworm-slim AS frontend-build
WORKDIR /workspace
RUN corepack enable && corepack prepare pnpm@11.25.0 --activate
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml .npmrc ./
COPY index.html vite.config.ts tsconfig.json ./
COPY src ./src
COPY public ./public
RUN pnpm install --frozen-lockfile && pnpm build

FROM python:3.12.8-slim-bookworm AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY backend/requirements.txt ./backend/requirements.txt
RUN python -m pip install --no-cache-dir --disable-pip-version-check -r backend/requirements.txt
COPY backend/app ./backend/app
COPY --from=frontend-build /workspace/dist ./dist
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.main:app", "--app-dir", "backend", "--host", "0.0.0.0", "--port", "8000"]
