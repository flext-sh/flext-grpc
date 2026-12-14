"""gRPC client manager implementation entity (ENFORCE-067: one class per module).

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import time
from collections.abc import MutableMapping
from typing import TYPE_CHECKING

import flext_grpc
from flext_grpc import p
from flext_grpc.services import _entities

if TYPE_CHECKING:
    from flext_grpc import t


class FlextGrpcClientManagerImpl:
    """Dedicated client connection management."""

    def __init__(self) -> None:
        """Initialize client manager with connection pooling."""
        super().__init__()
        self._active_channels: MutableMapping[str, p.Grpc.GrpcChannel] = {}
        self._connection_pool = _entities.FlextGrpcConnectionPoolImpl(
            max_size=flext_grpc.c.Grpc.CONNECTION_DEFAULT_POOL_SIZE,
        )
        self._metrics = _entities.FlextGrpcMetricsCollectorImpl()

    def connect(self, target: str) -> p.Result[p.Grpc.Client]:
        """Establish client connection with pooling.

        Args:
            target: gRPC server target address to connect to.

        Returns:
            The resulting ``p.Result[p.Grpc.Client]``.

        """
        if target in self._active_channels:
            return flext_grpc.u.Grpc.create_client_entity(target=target)
        channel_result = flext_grpc.u.Grpc.open_insecure_channel(target)
        if channel_result.failure:
            return flext_grpc.r[p.Grpc.Client].fail_op(
                "Connection",
                flext_grpc.u.Grpc.runtime_failure_message(channel_result),
            )
        grpc_channel = channel_result.value
        self._active_channels[target] = grpc_channel
        self._metrics.record_metric(f"{target}_connected_at", time.time())
        client_result = flext_grpc.u.Grpc.create_client_entity(target=target)
        if client_result.failure:
            _ = flext_grpc.u.Grpc.run_runtime(grpc_channel.close)
            del self._active_channels[target]
            return flext_grpc.r[p.Grpc.Client].from_failure(client_result)
        return client_result

    def disconnect(self, client: p.Grpc.Client) -> p.Result[p.Grpc.Client]:
        """Disconnect client and cleanup resources.

        Args:
            client: Client entity whose connection is closed.

        Returns:
            The resulting ``p.Result[p.Grpc.Client]``.

        """
        target = ""
        if client.channel is not None:
            target = client.channel.target or ""
        if target and target in self._active_channels:
            grpc_channel = self._active_channels[target]
            closing_result = flext_grpc.u.Grpc.run_runtime(grpc_channel.close)
            if closing_result.failure:
                return flext_grpc.r[p.Grpc.Client].fail_op(
                    "Disconnect",
                    flext_grpc.u.Grpc.runtime_failure_message(closing_result),
                )
            del self._active_channels[target]
        return flext_grpc.r[p.Grpc.Client].ok(client)

    def client_status(self, client: p.Grpc.Client) -> p.Result[p.Grpc.Payload]:
        """Get client connection status.

        Args:
            client: Client entity to inspect.

        Returns:
            The resulting ``p.Result[p.Grpc.Payload]``.

        """
        target = ""
        if client.channel is not None:
            target = client.channel.target or ""
        is_connected = bool(target and target in self._active_channels)
        return flext_grpc.r[p.Grpc.Payload].ok(
            flext_grpc.m.Grpc.Payload.from_values(
                connected=is_connected, target=target
            ),
        )

    def make_call(
        self,
        client: p.Grpc.Client,
        method: str,
        request: t.JsonMapping | None,
    ) -> p.Result[p.Grpc.Payload]:
        """Execute a gRPC call through the client.

        Args:
            client: Client entity used for the call.
            method: RPC method name to invoke.
            request: Optional request payload mapping.

        Returns:
            The resulting ``p.Result[p.Grpc.Payload]``.

        """
        target = ""
        if client.channel is not None:
            target = client.channel.target or ""
        if not target or target not in self._active_channels:
            return flext_grpc.e.fail_connection(
                target or "<unset>",
                options=flext_grpc.m.ExceptionFactoryOptions(
                    error="client not connected"
                ),
            )
        grpc_channel = self._active_channels[target]
        if method == flext_grpc.c.Grpc.ServiceMethod.ECHO.value:
            return self._call_echo(grpc_channel, request)
        if method == flext_grpc.c.Grpc.ServiceMethod.HEALTH_CHECK.value:
            return self._call_health_check(grpc_channel, request)
        return flext_grpc.r[p.Grpc.Payload].fail(f"Unsupported method: {method}")

    @staticmethod
    def _call_echo(
        channel: p.Grpc.GrpcChannel,
        request: t.JsonMapping | None,
    ) -> p.Result[p.Grpc.Payload]:
        """Run the generated Echo RPC and expose its reply as a payload.

        Returns:
            The resulting ``p.Result[p.Grpc.Payload]``.

        """
        echo_request = flext_grpc.u.validate_value(
            flext_grpc.m.Grpc.EchoRequest, request
        )
        if echo_request.failure:
            return flext_grpc.r[p.Grpc.Payload].from_failure(echo_request)
        echo_result = flext_grpc.u.Grpc.invoke_unary(
            channel,
            flext_grpc.c.Grpc.ServiceMethod.ECHO,
            echo_request.value,
            flext_grpc.m.Grpc.EchoResponse,
        )
        return echo_result.map(
            lambda echo_response: flext_grpc.m.Grpc.Payload.from_values(
                method=flext_grpc.c.Grpc.ServiceMethod.ECHO.value,
                message=echo_response.message,
                server_id=echo_response.server_id,
                timestamp=echo_response.timestamp,
            ),
        )

    @staticmethod
    def _call_health_check(
        channel: p.Grpc.GrpcChannel,
        request: t.JsonMapping | None,
    ) -> p.Result[p.Grpc.Payload]:
        """Run the generated HealthCheck RPC and expose its reply as a payload.

        Returns:
            The resulting ``p.Result[p.Grpc.Payload]``.

        """
        health_request = flext_grpc.u.validate_value(
            flext_grpc.m.Grpc.HealthRequest, request or {}
        )
        if health_request.failure:
            return flext_grpc.r[p.Grpc.Payload].from_failure(health_request)
        health_result = flext_grpc.u.Grpc.invoke_unary(
            channel,
            flext_grpc.c.Grpc.ServiceMethod.HEALTH_CHECK,
            health_request.value,
            flext_grpc.m.Grpc.HealthResponse,
        )
        return health_result.map(
            lambda health_response: flext_grpc.m.Grpc.Payload.from_values(
                method=flext_grpc.c.Grpc.ServiceMethod.HEALTH_CHECK.value,
                status=health_response.status,
                message=health_response.message,
            ),
        )


__all__: list[str] = ["FlextGrpcClientManagerImpl"]
