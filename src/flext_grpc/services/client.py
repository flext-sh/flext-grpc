"""Client connection service mixin for flext-grpc.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from flext_grpc import m, s
from flext_grpc.services._entities import FlextGrpcClientManagerImpl

if TYPE_CHECKING:
    from flext_grpc import p, t


class FlextGrpcClient(s):
    """Mixin providing client connection management for FlextGrpc facade."""

    GrpcClientManager: ClassVar[type[FlextGrpcClientManagerImpl]] = (
        FlextGrpcClientManagerImpl
    )

    _client_manager: FlextGrpcClientManagerImpl = m.PrivateAttr(
        default_factory=FlextGrpcClientManagerImpl,
    )

    def connect_client(self, target: str) -> p.Result[p.Grpc.Client]:
        """Establish a client connection through the dedicated manager.

        Args:
            target: gRPC server target address to connect to.

        Returns:
            The resulting ``p.Result[p.Grpc.Client]``.

        """
        return self._client_manager.connect(target)

    def disconnect_client(self, client: p.Grpc.Client) -> p.Result[p.Grpc.Client]:
        """Disconnect a client connection through the dedicated manager.

        Args:
            client: Client entity whose connection is closed.

        Returns:
            The resulting ``p.Result[p.Grpc.Client]``.

        """
        return self._client_manager.disconnect(client)

    def client_status(self, client: p.Grpc.Client) -> p.Result[p.Grpc.Payload]:
        """Fetch client connection status via the dedicated manager.

        Args:
            client: Client entity to inspect.

        Returns:
            The resulting ``p.Result[p.Grpc.Payload]``.

        """
        return self._client_manager.client_status(client)

    def make_call(
        self,
        client: p.Grpc.Client,
        method: str,
        request: t.JsonMapping | None,
    ) -> p.Result[p.Grpc.Payload]:
        """Execute an RPC call through the dedicated client manager.

        Args:
            client: Client entity used for the call.
            method: RPC method name to invoke.
            request: Optional request payload mapping.

        Returns:
            The resulting ``p.Result[p.Grpc.Payload]``.

        """
        return self._client_manager.make_call(
            client, method, request, timeout=self.grpc_config.Grpc.timeout
        )


__all__: list[str] = ["FlextGrpcClient"]
