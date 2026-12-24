"""Test configuration and fixtures for flext-grpc.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from threading import Event
from typing import TYPE_CHECKING

import pytest

from tests import (
    EchoResponse,
    FlextGrpc,
    FlextGrpcConnectionPoolImpl,
    FlextGrpcMetricsCollectorImpl,
    c,
    tm,
    u,
)

if TYPE_CHECKING:
    from collections.abc import Iterator


@pytest.fixture(name="slow_server")
def fixture_slow_server() -> Iterator[str]:
    """Serve loopback RPCs that answer only after one second.

    Yields:
        The ``host:port`` target of the live server.

    """
    release = Event()

    def _answer_late(_request: object, _context: object) -> EchoResponse:
        release.wait(1.0)
        return EchoResponse()

    with ThreadPoolExecutor(max_workers=2) as pool:
        server = tm.ok(u.Grpc.create_runtime_server(pool))
        port = tm.ok(u.Grpc.bind_insecure_port(server, "127.0.0.1:0"))
        handlers = dict.fromkeys(c.Grpc.ServiceMethod, _answer_late)
        tm.ok(u.Grpc.register_service(server, handlers))
        server.start()
        try:
            yield f"127.0.0.1:{port}"
        finally:
            release.set()
            server.stop(None).wait()


@pytest.fixture(name="grpc_facade")
def fixture_grpc_facade() -> FlextGrpc:
    """Build the canonical public gRPC facade.

    Returns:
        The resulting ``FlextGrpc``.

    """
    return FlextGrpc()


@pytest.fixture(name="connection_pool")
def fixture_connection_pool() -> FlextGrpcConnectionPoolImpl:
    """Build a connection pool service component.

    Returns:
        The resulting ``FlextGrpcConnectionPoolImpl``.

    """
    return FlextGrpcConnectionPoolImpl(max_size=5)


@pytest.fixture(name="metrics_collector")
def fixture_metrics_collector() -> FlextGrpcMetricsCollectorImpl:
    """Build a metrics collector service component.

    Returns:
        The resulting ``FlextGrpcMetricsCollectorImpl``.

    """
    return FlextGrpcMetricsCollectorImpl()
