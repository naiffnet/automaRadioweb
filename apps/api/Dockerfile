# RadioHub API (Fastify + Prisma) — production image
# Build context: repository root  (docker compose -f infra/compose/docker-compose.prod.yml build api)

FROM node:22-bookworm-slim AS build
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends openssl && rm -rf /var/lib/apt/lists/*
COPY apps/api/package.json apps/api/package-lock.json ./
RUN npm ci --ignore-scripts
COPY apps/api/prisma ./prisma
RUN npx prisma generate
COPY apps/api/tsconfig.json ./
COPY apps/api/src ./src
RUN npx tsc -p tsconfig.json && npm prune --omit=dev --ignore-scripts

FROM node:22-bookworm-slim AS runtime
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends openssl ca-certificates && rm -rf /var/lib/apt/lists/* \
    && useradd --system --uid 10001 --create-home radiohub \
    && mkdir -p /app/uploads /app/runtime /app/data && chown -R radiohub /app
ENV NODE_ENV=production \
    PORT=3001 \
    HOST=0.0.0.0 \
    RUNTIME_DIR=/app/runtime \
    LOCAL_STORAGE_PATH=/app/uploads/tracks
COPY --from=build --chown=radiohub /app/node_modules ./node_modules
COPY --from=build --chown=radiohub /app/dist ./dist
COPY --from=build --chown=radiohub /app/prisma ./prisma
COPY --chown=radiohub apps/api/package.json ./
USER radiohub
EXPOSE 3001
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD node -e "fetch('http://127.0.0.1:3001/health/liveness').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"
# SQLite until the Postgres migration (PLANO_IMPLEMENTACAO Fase 1): sync schema, then start.
CMD ["sh", "-c", "npx prisma db push --skip-generate && node dist/server.js"]
