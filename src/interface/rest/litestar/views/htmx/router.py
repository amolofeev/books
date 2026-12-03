from litestar import Router, get
from litestar.response import Response, Template

from src.settings import settings

from .authors import AuthorsHandler
from .books import BooksHandler
from .categories import CategoriesHandler


@get(path="/")
async def index() -> Template:
    return Template(
        "index.html",
    )


@get("/healthcheck")
async def healthcheck() -> dict:
    return {}


@get("/liveness")
async def liveness() -> dict:
    return {}


@get("/readiness")
async def readiness() -> dict:
    return {}


@get("/metrics")
async def metrics() -> Response[bytes]:
    body, headers = settings.metrics.render()
    return Response(
        body,
        headers=headers,
    )


router = Router(
    path="/",
    route_handlers=[
        healthcheck,
        liveness,
        readiness,
        metrics,
        index,
        AuthorsHandler,
        BooksHandler,
        CategoriesHandler,
    ],
)
