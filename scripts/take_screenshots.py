"""Save screenshots of the running stack in ./evidence (needs Playwright and Chromium)."""
import json
import os
import pathlib
import urllib.parse

from playwright.sync_api import Error, sync_playwright

GRAFANA = "http://localhost:3000"
DASHBOARD = f"{GRAFANA}/d/esof401-unit-converter?from=now-5m&to=now"
OUT = pathlib.Path("evidence")
OUT.mkdir(exist_ok=True)


def explore(expression):
    pane = {"a": {"datasource": "loki", "range": {"from": "now-10m", "to": "now"}, "queries": [
        {"refId": "A", "expr": expression, "queryType": "range",
         "datasource": {"type": "loki", "uid": "loki"}}]}}
    return f"{GRAFANA}/explore?" + urllib.parse.urlencode(
        {"schemaVersion": 1, "orgId": 1, "panes": json.dumps(pane)})


PAGES = {
    "app-home": "http://localhost:8000/",
    "app-health": "http://localhost:8000/health",
    "prometheus-targets": "http://localhost:9090/targets",
    "prometheus-alerts": "http://localhost:9090/alerts",
    "grafana-dashboard": DASHBOARD,
    "grafana-dashboard-errors-only": DASHBOARD + "&var-level=error",
    "loki-filter-error-level": explore('{job="unit-converter", level="error"} | json'),
    "loki-text-search": explore('{job="unit-converter"} |= "cannot convert" | json'),
}

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    # Without a fixed locale, headless Chromium can report one that Grafana cannot parse.
    page = browser.new_page(viewport={"width": 1440, "height": 1100}, locale="en-US")
    page.on("pageerror", lambda error: print("  page error:", str(error)[:300]))
    if "GRAFANA_ADMIN_PASSWORD" in os.environ:
        page.request.post(f"{GRAFANA}/login", data={
            "user": "admin", "password": os.environ["GRAFANA_ADMIN_PASSWORD"]})
    for name, url in PAGES.items():
        try:
            page.goto(url, wait_until="load", timeout=30000)
            if url.startswith(GRAFANA):
                page.wait_for_selector("main, [data-testid*='panel']", timeout=60000)
            page.wait_for_timeout(7000)
            page.screenshot(path=OUT / f"{name}.png")
            print("saved", name)
        except Error as error:  # one failed page must not lose the others
            print("could not save", name, "-", str(error).splitlines()[0])
    browser.close()
