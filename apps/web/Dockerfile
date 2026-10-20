FROM node:20-alpine AS base

WORKDIR /app

COPY apps/web/package.json ./apps/web/
WORKDIR /app/apps/web
RUN npm install

WORKDIR /app
COPY . .

WORKDIR /app/apps/web
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm run build

EXPOSE 3000

CMD ["npm", "run", "start"]
