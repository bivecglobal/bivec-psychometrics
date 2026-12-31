FROM python:3.12-slim

LABEL org.opencontainers.image.title="bivec-psychometrics MCP Server" \
      org.opencontainers.image.description="Zero-PII deterministic Spanish psychometrics, 22-country crisis routing, BIVEC-PSY v1.0 & EBICglasso psychometric networks MCP server (MIT, 0 external deps)." \
      org.opencontainers.image.url="https://somosbivec.com/" \
      org.opencontainers.image.source="https://github.com/bivecglobal/bivec-psychometrics" \
      org.opencontainers.image.licenses="MIT" \
      io.modelcontextprotocol.server.name="io.github.bivecglobal/bivec-psychometrics"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY pyproject.toml LICENSE README.md ./
COPY src/ ./src/

RUN pip install --no-cache-dir --no-deps . \
    && useradd --create-home --uid 10001 bivec

USER bivec
ENTRYPOINT ["bivec-mcp"]
