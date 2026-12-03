import time
from typing import TYPE_CHECKING

from src.interface.rest.litestar.middlewares.common import path_to_route_name


if TYPE_CHECKING:
    from litestar.types import Message, Receive, Scope, Send

from litestar.enums import ScopeType
from litestar.middleware import AbstractMiddleware

from src.settings import settings


class PrometheusMiddleware(AbstractMiddleware):
    # Base class declares `scopes` as an instance attribute and supports overriding it this way.
    scopes = {ScopeType.HTTP}  # noqa: RUF012

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        labels: dict[str, str] = {
            "service": settings.app.NAME,
            "node": settings.log.pod.node or "",
            "image": settings.log.pod.image or "",
            "path": path_to_route_name(scope["app"], scope["path"]),
            "method": scope["method"],
        }

        request_start_ns = time.perf_counter_ns()

        async def wrap_send(message: Message) -> None:
            if message["type"] == "http.response.start":
                request_end_ns = time.perf_counter_ns()
                request_duration_ms = (request_end_ns - request_start_ns) // 1000000
                labels.update({"status_code": str(message["status"])})
                settings.metrics.http_requests_latency.observe(labels, request_duration_ms)
            await send(message)

        await self.app(scope, receive, wrap_send)
