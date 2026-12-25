"""Send normal, invalid, slow and failing requests. Uses only the standard library."""
import argparse
import random
import time
import urllib.error
import urllib.request

NORMAL = ["/", "/units", "/convert?value=10&from=km&to=mi", "/convert?value=25&from=c&to=f",
          "/convert?value=3&from=lb&to=kg"]
INVALID = ["/convert?value=abc&from=km&to=mi", "/convert?value=5&from=km&to=kg", "/missing"]

parser = argparse.ArgumentParser()
parser.add_argument("--url", default="http://localhost:8000")
parser.add_argument("--seconds", type=int, default=60)
args = parser.parse_args()

counts = {}
end = time.time() + args.seconds
while time.time() < end:
    kind = random.choices(["normal", "invalid", "slow", "error"], weights=[80, 12, 2, 6])[0]
    path = {"normal": random.choice(NORMAL), "invalid": random.choice(INVALID),
            "slow": "/demo/slow", "error": "/demo/error"}[kind]
    try:
        with urllib.request.urlopen(args.url + path, timeout=10) as response:
            status = response.status
    except urllib.error.HTTPError as error:
        status = error.code
    counts[status] = counts.get(status, 0) + 1
    time.sleep(random.uniform(0.05, 0.25))
print("responses by status:", dict(sorted(counts.items())))
