"""Fail if metrics did not reach Prometheus or logs did not reach Loki."""
import json
import sys
import time
import urllib.parse
import urllib.request

PROMETHEUS = "http://localhost:9090/api/v1/query"
LOKI = "http://localhost:3100/loki/api/v1/query"
CHECKS = [
    ("Prometheus scrapes the application", PROMETHEUS, 'up{job="unit-converter"} == 1'),
    ("Prometheus counted 5xx responses", PROMETHEUS, 'sum(http_requests_total{status="500"}) > 0'),
    ("Loki has info logs", LOKI, 'sum(count_over_time({job="unit-converter", level="info"}[10m]))'),
    ("Loki has error logs", LOKI, 'sum(count_over_time({job="unit-converter", level="error"}[10m]))'),
]


def query(url, expression):
    with urllib.request.urlopen(f"{url}?{urllib.parse.urlencode({'query': expression})}", timeout=10) as response:
        return json.load(response)["data"]["result"]


failed = False
for name, url, expression in CHECKS:
    result = []
    for _ in range(10):  # logs and metrics need a few seconds to arrive
        try:
            result = query(url, expression)
        except OSError as error:
            print("  retrying:", error)
        if result:
            break
        time.sleep(3)
    print(("OK    " if result else "FAILED"), name, "->", result[0]["value"][1] if result else "no data")
    failed = failed or not result
sys.exit(failed)
