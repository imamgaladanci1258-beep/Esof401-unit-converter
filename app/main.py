"""Unit converter web API with a health check, JSON logs and Prometheus metrics."""
import math
import os
import time

from flask import Flask, Response, g, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from werkzeug.exceptions import HTTPException

from app.converter import ConversionError, convert, supported_units
from app.logging_setup import configure_logging

REQUESTS = Counter("http_requests_total", "HTTP requests handled", ["method", "endpoint", "status"])
LATENCY = Histogram("http_request_duration_seconds", "HTTP response time in seconds", ["endpoint"])
CONVERSIONS = Counter("conversions_total", "Successful conversions", ["source", "target"])

QUIET_PATHS = {"/metrics", "/health"}  # polled every few seconds, so not logged
STARTED = time.time()


def create_app():
    app = Flask(__name__)
    log = configure_logging()
    demo_enabled = os.getenv("DEMO_ENDPOINTS", "false").lower() == "true"

    @app.before_request
    def start_timer():
        g.start = time.perf_counter()

    @app.after_request
    def record_request(response):
        duration = time.perf_counter() - g.start
        # Use the route pattern, not the raw URL, to keep the number of label values small.
        endpoint = request.url_rule.rule if request.url_rule else "unmatched"
        if request.path != "/metrics":
            REQUESTS.labels(request.method, endpoint, response.status_code).inc()
            LATENCY.labels(endpoint).observe(duration)
        if request.path not in QUIET_PATHS:
            fields = {
                "method": request.method,
                "path": request.path,
                "status": response.status_code,
                "duration_ms": round(duration * 1000, 2),
            }
            if response.status_code >= 500:
                log.error("request failed", extra=fields)
            elif response.status_code >= 400:
                log.warning("request rejected", extra=fields)
            else:
                log.info("request completed", extra=fields)
        return response

    @app.errorhandler(Exception)
    def handle_error(error):
        if isinstance(error, HTTPException):
            return jsonify(error=error.description), error.code
        log.error("unhandled exception", exc_info=error, extra={"path": request.path})
        return jsonify(error="internal server error"), 500

    @app.get("/")
    def index():
        return jsonify(
            service="unit-converter",
            student=os.getenv("STUDENT_NAME", "unknown"),
            student_id=os.getenv("STUDENT_ID", "unknown"),
            example="/convert?value=10&from=km&to=mi",
        )

    @app.get("/units")
    def units():
        return jsonify(supported_units())

    @app.get("/convert")
    def convert_units():
        source, target = request.args.get("from", ""), request.args.get("to", "")
        try:
            value = float(request.args.get("value", ""))
            if not math.isfinite(value):
                raise ValueError
        except ValueError:
            log.warning("invalid number", extra={"detail": request.args.get("value", "")[:50]})
            return jsonify(error="'value' must be a number"), 400
        try:
            result = convert(value, source, target)
        except ConversionError as error:
            log.warning("conversion not possible", extra={"detail": str(error)[:100]})
            return jsonify(error=str(error)), 400
        CONVERSIONS.labels(source.lower(), target.lower()).inc()
        return jsonify({"value": value, "from": source, "to": target, "result": round(result, 6)})

    @app.get("/health")
    def health():
        return jsonify(status="ok", uptime_seconds=round(time.time() - STARTED, 1))

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(), content_type=CONTENT_TYPE_LATEST)

    if demo_enabled:
        # Only for the demonstration: creates one real exception or one slow response.
        @app.get("/demo/<any(error, slow):kind>")
        def demo(kind):
            if kind == "error":
                raise RuntimeError("simulated failure for the observability demo")
            time.sleep(1.2)
            return jsonify(message="slow response finished")

    log.info("application started")
    return app
