FROM node:26-bookworm-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY src ./src
ENV NODE_ENV=development
RUN npm run build -- --sourcemap

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
