# HMS container image (issue #17): Python 3.12, gunicorn, non-root, SQLite on a volume.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HMS_ENV=production \
    DATABASE_URL=sqlite:////data/HMS.db \
    FLASK_APP=hms

WORKDIR /app

# Runtime dependencies only (no test or metrics tools in the image).
COPY requirements.txt .
RUN pip install -r requirements.txt

# Unprivileged user that owns only the data directory.
RUN groupadd --system --gid 10001 hms \
    && useradd --system --uid 10001 --gid hms --no-create-home --shell /usr/sbin/nologin hms \
    && mkdir /data && chown hms:hms /data

COPY hms/ ./hms/
COPY docker/entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod 0755 /usr/local/bin/entrypoint.sh

USER hms
VOLUME ["/data"]
EXPOSE 8000

# python:3.12-slim has no curl; the standard library is enough.
HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2).status == 200 else 1)"

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
# --no-control-socket: gunicorn 27 otherwise opens a control socket in $HOME,
# which this user does not have (and the app does not need).
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--access-logfile", "-", "--no-control-socket", "hms:create_app()"]
