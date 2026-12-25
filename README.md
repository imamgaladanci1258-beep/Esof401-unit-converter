# Unit Converter: package, deploy and observe

ESOF401 Software Deployment and Maintenance, final assignment
**Mustapha Imam Galadanchi, 20262022005, Software Engineering**

A small Flask web API that converts length, weight and temperature units. It is packaged with Docker, built and tested by GitHub Actions, monitored with Prometheus and Grafana, and its logs are searchable in Grafana Loki.

| Phase | Tool | Configuration |
|---|---|---|
| Packaging | Docker and Compose | `Dockerfile`, `docker-compose.yml` |
| Deployment (CI/CD) | GitHub Actions | `.github/workflows/ci.yml` |
| Monitoring | Prometheus and Grafana | `monitoring/` |
| Logging (bonus) | Grafana Loki, with Grafana Alloy as collector | `logging/` |

## Start everything

You need Docker with Compose, and free ports 3000, 3100, 8000 and 9090.

```bash
cp .env.example .env        # then open .env and choose a Grafana password
docker compose up -d --build --wait
```

| What | Address |
|---|---|
| Application | http://localhost:8000 |
| Prometheus | http://localhost:9090 |
| Grafana (user `admin`, password from `.env`) | http://localhost:3000 |

The dashboard is in Grafana under **Dashboards**, named "Unit Converter - Mustapha Imam Galadanchi - 20262022005".

## Endpoints

| Endpoint | Purpose |
|---|---|
| `GET /` | Service information |
| `GET /units` | Supported units |
| `GET /convert?value=10&from=km&to=mi` | Convert a value |
| `GET /health` | Health status |
| `GET /metrics` | Prometheus metrics |
| `GET /demo/error`, `GET /demo/slow` | Create a real error or a slow response; only when `DEMO_ENDPOINTS=true` |

## Generate traffic and look at the results

```bash
python3 scripts/generate_traffic.py --seconds 90   # normal, invalid, slow and failing requests
python3 scripts/check_stack.py                     # confirms that metrics and logs arrived
```

In Grafana, use the **Log level** and **Search logs** boxes on the dashboard, or open **Explore**, choose Loki and run:

```
{job="unit-converter", level="error"} | json
{job="unit-converter"} |= "cannot convert"
```

## Run the tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## Pipeline

Every push to `main` runs **build → test → package → observe**. `package` pushes the image to GitHub Container Registry. `observe` starts the full stack, sends traffic, checks Prometheus and Loki, and saves screenshots to the run's `evidence` artifact and to the `evidence` branch.

## Stop

```bash
docker compose down       # add -v to delete stored metrics and logs too
```
