"""gRPC server manager implementation entity (ENFORCE-067: one class per module).

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import time
from collections.abc import MutableMapping
from concurrent.futures import ThreadPoolExecutor

import flext_grpc
from flext_grpc import p
from flext_grpc.services import _entities


class FlextGrpcServerManagerImpl:
    """Dedicated server lifecycle management."""

    def __init__(self) -> None:
        """Initialize server manager with metrics tracking."""
        super().__init__()
        self._active_servers: MutableMapping[str, p.Grpc.GrpcServer] = {}
        self._metrics = _entities.FlextGrpcMetricsCollectorImpl()
        self._thread_pool = ThreadPoolExecutor(
            max_workers=50,
            thread_name_prefix="flext-grpc-server",
        )

    def server_metrics(
        self,
        server: p.Grpc.Server,
    ) -> p.Result[p.Grpc.Payload]:
        """Get server metrics.

        Args:
            server: Server entity to inspect.

        Returns:
            The resulting ``p.Result[p.Grpc.Payload]``.

        """
        server_key = f"{server.host}:{server.port}"
        started_at_raw = self._metrics.metric(f"{server_key}_started_at")
        stopped_at_raw = self._metrics.metric(f"{server_key}_stopped_at")
        started_at_str: str = str(started_at_raw) if started_at_raw is not None else ""
        stopped_at_str: str = str(stopped_at_raw) if stopped_at_raw is not None else ""
        return flext_grpc.r[p.Grpc.Payload].ok(
            flext_grpc.m.Grpc.Payload.from_values(
                is_active=server_key in self._active_servers,
                started_at=started_at_str,
                stopped_at=stopped_at_str,
            ),
        )

    def start_server(
        self,
        server: p.Grpc.Server,
    ) -> p.Result[p.Grpc.Server]:
        """Start a gRPC server with proper lifecycle.

        Args:
            server: Server entity to transition to running.

        Returns:
            The resulting ``p.Result[p.Grpc.Server]``.

        """
        server_key = f"{server.host}:{server.port}"
        result: p.Result[p.Grpc.Server]
        if server_key in self._active_servers:
            result = flext_grpc.r[p.Grpc.Server].fail(
                f"Server already running: {server_key}",
            )
        else:
            try:
                result = self._start_new_server(server_key, server)
            except (ConnectionError, TimeoutError) as e:
                result = flext_grpc.r[p.Grpc.Server].fail_op("Server start", e)
        return result

    def stop_server(
        self,
        server: p.Grpc.Server,
    ) -> p.Result[p.Grpc.Server]:
        """Stop a gRPC server gracefully.

        Args:
            server: Server entity to transition to stopped.

        Returns:
            The resulting ``p.Result[p.Grpc.Server]``.

        """
        server_key = f"{server.host}:{server.port}"
        if server_key not in self._active_servers:
            return flext_grpc.r[p.Grpc.Server].fail(
                f"No active server: {server_key}",
            )
        try:
            return self._stop_active_server(server_key, server)
        except (ConnectionError, TimeoutError) as e:
            return flext_grpc.r[p.Grpc.Server].fail_op("Server stop", e)

    def _start_new_server(
        self,
        server_key: str,
        server: p.Grpc.Server,
    ) -> p.Result[p.Grpc.Server]:
        """Start a server that is not already registered as active.

        Args:
            server_key: Registry key tracking the active server.
            server: Server entity to start.

        Returns:
            The resulting ``p.Result[p.Grpc.Server]``.

        """
        starting_result = server.start()
        if starting_result.failure:
            return starting_result
        starting_server = starting_result.value
        bound_result = self._create_bound_runtime_server(starting_server)
        if bound_result.failure:
            return flext_grpc.r[p.Grpc.Server].fail(
                f"Server start failed: "
                f"{flext_grpc.u.Grpc.runtime_failure_message(bound_result)}",
            )
        grpc_server = bound_result.value
        registration_result = flext_grpc.u.Grpc.register_service(
            grpc_server,
            _entities.FlextGrpcServiceHandlerImpl(server_id=server_key).rpc_handlers(),
        )
        if registration_result.failure:
            return flext_grpc.r[p.Grpc.Server].fail(
                "Server start failed: "
                f"{flext_grpc.u.Grpc.runtime_failure_message(registration_result)}",
            )
        return self._activate_runtime_server(server_key, starting_server, grpc_server)

    def _create_bound_runtime_server(
        self,
        starting_server: p.Grpc.Server,
    ) -> p.Result[p.Grpc.GrpcServer]:
        """Create a runtime server and bind it to the configured address.

        Args:
            starting_server: Server entity providing the bind address and
                services.

        Returns:
            The resulting ``p.Result[p.Grpc.GrpcServer]``.

        """
        server_result = flext_grpc.u.Grpc.create_runtime_server(self._thread_pool)
        if server_result.failure:
            return flext_grpc.r[p.Grpc.GrpcServer].fail(
                flext_grpc.u.Grpc.runtime_failure_message(server_result),
                exception=server_result.exception,
            )
        grpc_server = server_result.value
        bind_result = flext_grpc.u.Grpc.bind_insecure_port(
            grpc_server,
            f"{starting_server.host}:{starting_server.port}",
        )
        if bind_result.failure:
            return flext_grpc.r[p.Grpc.GrpcServer].fail(
                flext_grpc.u.Grpc.runtime_failure_message(bind_result),
                exception=bind_result.exception,
            )
        return flext_grpc.r[p.Grpc.GrpcServer].ok(grpc_server)

    def _activate_runtime_server(
        self,
        server_key: str,
        starting_server: p.Grpc.Server,
        grpc_server: p.Grpc.GrpcServer,
    ) -> p.Result[p.Grpc.Server]:
        """Start the runtime server and mark the domain server as running.

        Returns:
            The resulting ``p.Result[p.Grpc.Server]``.

        """
        start_result = flext_grpc.u.Grpc.run_runtime(grpc_server.start)
        if start_result.failure:
            return flext_grpc.r[p.Grpc.Server].fail(
                f"Server start failed: "
                f"{flext_grpc.u.Grpc.runtime_failure_message(start_result)}",
            )
        self._active_servers[server_key] = grpc_server
        self._metrics.record_metric(f"{server_key}_started_at", time.time())
        return starting_server.mark_running()

    def _stop_active_server(
        self,
        server_key: str,
        server: p.Grpc.Server,
    ) -> p.Result[p.Grpc.Server]:
        """Stop a registered active server and record stop metrics.

        Returns:
            The resulting ``p.Result[p.Grpc.Server]``.

        """
        stopping_result: p.Result[p.Grpc.Server] = server.stop()
        if stopping_result.failure:
            return stopping_result
        stopping_server = stopping_result.value
        grpc_server = self._active_servers[server_key]
        stop_result = flext_grpc.u.Grpc.call_runtime(
            lambda: grpc_server.stop(
                grace=flext_grpc.c.Grpc.NETWORK_DEFAULT_GRACEFUL_SHUTDOWN_TIMEOUT,
            ),
        )
        if stop_result.failure:
            return flext_grpc.r[p.Grpc.Server].fail(
                f"Server stop failed: "
                f"{flext_grpc.u.Grpc.runtime_failure_message(stop_result)}",
            )
        del self._active_servers[server_key]
        self._metrics.record_metric(f"{server_key}_stopped_at", time.time())
        return stopping_server.mark_stopped()


__all__: list[str] = ["FlextGrpcServerManagerImpl"]
