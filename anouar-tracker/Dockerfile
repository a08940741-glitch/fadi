# ANOUAR TRACKER container. No npm install needed: the app has no dependencies.
FROM node:22-alpine
WORKDIR /app
ENV NODE_ENV=production DATA_DIR=/data HOST=0.0.0.0 PORT=8767
COPY package.json server.js ./
COPY src ./src
COPY scripts ./scripts
COPY public ./public
RUN mkdir -p /data && chown -R node:node /data /app
USER node
VOLUME ["/data"]
EXPOSE 8767
CMD ["node", "--disable-warning=ExperimentalWarning", "server.js"]
