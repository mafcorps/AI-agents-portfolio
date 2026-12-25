FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
COPY microagents ./microagents
RUN pip install --no-cache-dir ".[api]" && useradd -m app && mkdir runs && chown app runs
USER app
EXPOSE 8020
HEALTHCHECK CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8020/health', timeout=3)"
CMD ["python", "-m", "microagents", "serve", "--host", "0.0.0.0"]
