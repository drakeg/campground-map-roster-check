FROM python:3.13-slim-bookworm@sha256:e7eb637a371cde6969075753238611dfda78dc9eeea4b5790708ebf4f1addee7
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY rostercheck rostercheck
COPY fixtures/roster.csv fixtures/sites.geojson /app/fixtures/
COPY LICENSE /app/LICENSE
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN mkdir /data && useradd --uid 10001 --no-create-home appuser && chown 10001:10001 /data
ENTRYPOINT ["python", "-m", "rostercheck"]
