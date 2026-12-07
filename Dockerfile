# Small official base image = fewer packages = fewer vulnerabilities for Trivy to find
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Apply the latest Debian security patches (Trivy flagged openssl, zstd...)
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

# Install dependencies first so Docker can cache this layer
# Then remove pip and setuptools: the running app does not need them,
# and Trivy flagged an old setuptools (also vendored inside pip). Less tools = less attack surface.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && pip uninstall -y setuptools \
    && python -m pip uninstall -y pip

COPY app.py .

# Never run the app as root inside the container
RUN useradd --create-home --uid 10001 appuser
USER appuser

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/health')" || exit 1

CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "1", "--threads", "4", "app:app"]
