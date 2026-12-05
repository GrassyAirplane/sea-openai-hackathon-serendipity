# Build context: repository root.
FROM node:24-slim
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm install --no-audit --no-fund
COPY frontend ./
COPY asset /app/asset
# The city view is proxied through this app at /world-view.
ARG NEXT_PUBLIC_MALAYSIA_CITY_ORIGIN=/world-view
ENV NEXT_PUBLIC_MALAYSIA_CITY_ORIGIN=$NEXT_PUBLIC_MALAYSIA_CITY_ORIGIN
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm run build
ENV NODE_ENV=production
CMD ["sh", "-c", "exec node_modules/.bin/next start -H 0.0.0.0 -p ${PORT:-3000}"]
