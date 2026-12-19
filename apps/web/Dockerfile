# RadioHub Web Studio (Next.js 15) — production image
# Build context: repository root. NEXT_PUBLIC_* values are baked in at build time.

FROM node:22-bookworm-slim AS build
WORKDIR /app
ARG NEXT_PUBLIC_API_URL
ARG NEXT_PUBLIC_WS_PORT
ENV NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL} \
    NEXT_PUBLIC_WS_PORT=${NEXT_PUBLIC_WS_PORT} \
    NEXT_TELEMETRY_DISABLED=1
COPY apps/web/package.json apps/web/package-lock.json ./
RUN npm ci --ignore-scripts
COPY apps/web ./
RUN rm -f .env.local && npm run build

FROM node:22-bookworm-slim AS runtime
WORKDIR /app
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 PORT=3000 HOSTNAME=0.0.0.0
RUN useradd --system --uid 10001 radiohub
COPY --from=build --chown=radiohub /app/.next/standalone ./
COPY --from=build --chown=radiohub /app/.next/static ./.next/static
COPY --from=build --chown=radiohub /app/public ./public
USER radiohub
EXPOSE 3000
CMD ["node", "server.js"]
