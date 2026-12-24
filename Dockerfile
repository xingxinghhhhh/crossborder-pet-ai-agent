FROM python:3.12-slim
WORKDIR /app
COPY . /app
ENV HOST=0.0.0.0
# 可选大模型配置（运行时注入，不要把真实Key写进镜像）：
# docker run -e LLM_API_KEY=... -e LLM_BASE_URL=https://api.deepseek.com/v1 -e LLM_MODEL=deepseek-chat
EXPOSE 8765
CMD ["python", "run.py", "8765"]
