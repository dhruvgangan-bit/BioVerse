"""Serve the public BioVerse interface and its existing chat API."""

import os
from pathlib import Path
import sys

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import uvicorn


def main() -> None:
    root = Path(__file__).resolve().parent
    web_root = root / "frontend" / "public-ui" / "dist"
    backend = root / "backend"
    sys.path.insert(0, str(backend))
    os.chdir(backend)

    from main import add_security_headers, library_stats
    from routes.chat import router as chat_router

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.middleware("http")(add_security_headers)
    app.include_router(chat_router)
    app.add_api_route("/api/library/stats", library_stats, methods=["GET"])
    app.mount("/assets", StaticFiles(directory=web_root), name="assets")

    def public_page(filename: str) -> FileResponse:
        return FileResponse(web_root / filename, headers={
            "Cache-Control": "no-cache",
            "Content-Security-Policy": (
                "default-src 'self'; style-src 'self' 'unsafe-inline'; "
                "object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
            ),
        })

    @app.get("/")
    def public_chat() -> FileResponse:
        return public_page("index.html")

    @app.get("/molecules")
    def public_molecules() -> FileResponse:
        return public_page("molecules.html")

    # The existing Render service already checks this path.
    @app.get("/_stcore/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "10000")))


if __name__ == "__main__":
    main()
