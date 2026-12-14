"""HTTP layer of the web interface: FastAPI routes over `detechum_ui.service`.

Pasted text must stay on this computer. The server listens on 127.0.0.1 only (see server.py), and
the checks below also stop a web page open in the same browser from sending text to it: requests
must name this host, must come from this origin when they carry an Origin header, and must send JSON,
which a cross origin page cannot do without a preflight this server never grants.
"""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware

from detechum_ui.service import Service, ServiceError

STATIC = Path(__file__).with_name("static")
LOCAL_HOSTS = ("127.0.0.1", "localhost")
SECURITY_HEADERS = {
    "Content-Security-Policy": ("default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
                                "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}


class ScoreRequest(BaseModel):
    text: str
    calibration: str | None = None
    kind: str | None = None
    explain: bool = True
    demo_score: float | None = None


def create_app(service: Service, port: int) -> FastAPI:
    app = FastAPI(title="Detechum", docs_url=None, redoc_url=None, openapi_url=None)
    origins = {f"http://{host}:{port}" for host in LOCAL_HOSTS}

    @app.middleware("http")
    async def guard(request: Request, call_next):
        origin = request.headers.get("origin")
        if origin is not None and origin not in origins:
            return JSONResponse({"error": "requests from other sites are refused"}, 403)
        if request.method == "POST" and not request.headers.get("content-type", "").startswith("application/json"):
            return JSONResponse({"error": "send the request as application/json"}, 415)
        response = await call_next(request)
        response.headers.update(SECURITY_HEADERS)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    # Added last so it runs first: a request that names another host never reaches the routes.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=list(LOCAL_HOSTS))

    @app.exception_handler(ServiceError)
    async def service_error(_: Request, exc: ServiceError):
        return JSONResponse({"error": str(exc)}, exc.status)

    @app.get("/api/status")
    def status():
        return service.status()

    @app.get("/api/calibrations")
    def calibrations():
        return service.calibrations()

    @app.post("/api/score")
    def score(body: ScoreRequest):
        # A plain def runs in a worker thread, so a long analysis does not block /api/status.
        return service.score(body.text, body.calibration, body.kind, body.explain, demo_score=body.demo_score)

    app.mount("/", StaticFiles(directory=STATIC, html=True), name="static")
    return app
