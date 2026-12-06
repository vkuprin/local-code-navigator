# Ground-truth helper for the TypeScript benchmark: the TypeScript compiler's own
# findReferences and getImplementationAtPosition over a read-only corpus at /app.
FROM node:22-slim
WORKDIR /opt/tsrefs
RUN npm init -y >/dev/null && npm install --no-audit --no-fund typescript@5.9.3 >/dev/null
COPY refs.js /opt/tsrefs/refs.js
ENTRYPOINT ["node", "--max-old-space-size=6144", "/opt/tsrefs/refs.js"]
