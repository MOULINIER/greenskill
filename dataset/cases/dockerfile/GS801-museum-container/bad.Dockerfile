FROM node:latest
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm install
COPY src ./src
COPY public ./public
RUN npm run build
EXPOSE 8080
CMD ["node", "dist/server.js"]
