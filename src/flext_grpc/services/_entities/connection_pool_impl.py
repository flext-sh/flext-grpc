"""Connection pool implementation entity (ENFORCE-067: one class per module).

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import threading
from queue import Queue

import flext_grpc
from flext_grpc import p


class FlextGrpcConnectionPoolImpl:
    """Generic connection pool with resource management."""

    def __init__(self, max_size: int = 10) -> None:
        """Initialize the connection pool.

        Args:
            max_size: Maximum number of pooled connections.

        """
        super().__init__()
        self._pool: Queue[p.Grpc.GrpcChannel] = Queue(maxsize=max_size)
        self._active: set[p.Grpc.GrpcChannel] = set()
        self._lock = threading.RLock()

    def acquire(self) -> p.Result[p.Grpc.GrpcChannel]:
        """Acquire a connection from the pool.

        Returns:
            The resulting ``p.Result[p.Grpc.GrpcChannel]``.

        """
        with self._lock:
            if not self._pool.empty():
                conn = self._pool.get_nowait()
                self._active.add(conn)
                return flext_grpc.r[p.Grpc.GrpcChannel].ok(conn)
            return flext_grpc.e.fail_not_found("connection", "available")

    def cleanup(self) -> p.Result[bool]:
        """Close and drop all pooled connections.

        Returns:
            The resulting ``p.Result[bool]``.

        """
        with self._lock:
            self._active.clear()
            while not self._pool.empty():
                _ = self._pool.get_nowait()
        return flext_grpc.r[bool].ok(value=True)

    def release(self, connection: p.Grpc.GrpcChannel) -> p.Result[bool]:
        """Release a connection back to the pool.

        Args:
            connection: Channel previously acquired from the pool.

        Returns:
            The resulting ``p.Result[bool]``.

        """
        with self._lock:
            if connection in self._active:
                self._active.remove(connection)
                if not self._pool.full():
                    self._pool.put_nowait(connection)
            return flext_grpc.r[bool].ok(value=True)


__all__: list[str] = ["FlextGrpcConnectionPoolImpl"]
