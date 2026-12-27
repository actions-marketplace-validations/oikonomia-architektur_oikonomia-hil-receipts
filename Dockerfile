FROM python:3.11-slim
WORKDIR /app
COPY . .
ENTRYPOINT ["python", "tools/oik_mcp_preflight_server.py"]
