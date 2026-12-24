"""gRPC service, configuration and metrics protocol contracts.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Mapping

    from flext_grpc._protocols import (
        FlextGrpcProtocolsChannel,
        FlextGrpcProtocolsServer,
    )


if TYPE_CHECKING:
    from flext_core import FlextProtocols

    from flext_grpc import t
    from flext_grpc._protocols import FlextGrpcProtocolsRuntimeModels


class FlextGrpcProtocolsService:
    """gRPC service protocol contracts composed into ``p.Grpc``."""

    @runtime_checkable
    class GrpcMethodHandler(Protocol):
        """Protocol for gRPC method handlers (duck typing)."""

    @runtime_checkable
    class Metrics(Protocol):
        """Protocol for gRPC metrics collection and monitoring."""

        def collect_client_metrics(
            self,
            channel: FlextGrpcProtocolsChannel.GrpcChannel,
        ) -> FlextProtocols.Result[Mapping[str, t.Numeric | str]]:
            """Collect gRPC client metrics.

            Args:
                channel: Channel to measure.

            Returns:
                The resulting ``p.Result[Mapping[str, t.Numeric | str]]``.

            """
            ...

        def collect_server_metrics(
            self,
            server: FlextGrpcProtocolsServer.GrpcServer,
        ) -> FlextProtocols.Result[Mapping[str, t.Numeric | str]]:
            """Collect gRPC server metrics.

            Args:
                server: Server to measure.

            Returns:
                The resulting ``p.Result[Mapping[str, t.Numeric | str]]``.

            """
            ...

        def collect_stream_metrics(
            self,
            stream: FlextGrpcProtocolsRuntimeModels.GrpcStream,
        ) -> FlextProtocols.Result[Mapping[str, t.Numeric | str]]:
            """Collect gRPC stream metrics.

            Args:
                stream: Stream to measure.

            Returns:
                The resulting ``p.Result[Mapping[str, t.Numeric | str]]``.

            """
            ...

        def global_metrics(
            self,
        ) -> FlextProtocols.Result[Mapping[str, t.Numeric | str]]:
            """Get global gRPC metrics.

            Returns:
                The resulting ``p.Result[Mapping[str, t.Numeric | str]]``.

            """
            ...

        def start_metrics_collection(
            self,
            *,
            interval: float = 60.0,
        ) -> FlextProtocols.Result[bool]:
            """Start automatic metrics collection.

            Args:
                interval: Collection interval in seconds.

            Returns:
                The resulting ``p.Result[bool]``.

            """
            ...

        def stop_metrics_collection(self) -> FlextProtocols.Result[bool]:
            """Stop automatic metrics collection.

            Returns:
                The resulting ``p.Result[bool]``.

            """
            ...

    @runtime_checkable
    class Configuration(Protocol):
        """Protocol for gRPC configuration management."""

        def create_client_config(
            self,
            target: str,
            options: Mapping[str, t.JsonValue | None] | None = None,
        ) -> FlextProtocols.Result[Mapping[str, t.Scalar]]:
            """Create gRPC client configuration.

            Args:
                target: gRPC server target address.
                options: Optional client options keyed by name.

            Returns:
                The resulting ``p.Result[Mapping[str, t.Scalar]]``.

            """
            ...

        def create_server_config(
            self,
            host: str,
            port: int,
            options: Mapping[str, t.JsonValue | None] | None = None,
        ) -> FlextProtocols.Result[Mapping[str, t.Scalar]]:
            """Create gRPC server configuration.

            Args:
                host: Server bind host address.
                port: Server listen port number.
                options: Optional server options keyed by name.

            Returns:
                The resulting ``p.Result[Mapping[str, t.Scalar]]``.

            """
            ...

        def parse_address(
            self,
            address: str,
        ) -> FlextProtocols.Result[tuple[str, int]]:
            """Parse gRPC address string.

            Args:
                address: Address in the form ``host:port``.

            Returns:
                The resulting ``p.Result[tuple[str, int]]``.

            """
            ...

        def validate_address(self, address: str) -> FlextProtocols.Result[bool]:
            """Validate gRPC address format.

            Args:
                address: Address candidate.

            Returns:
                The resulting ``p.Result[bool]``.

            """
            ...

        def validate_config(self) -> FlextProtocols.Result[bool]:
            """Validate gRPC configuration.

            Returns:
                The resulting ``p.Result[bool]``.

            """
            ...


__all__: list[str] = ["FlextGrpcProtocolsService"]
