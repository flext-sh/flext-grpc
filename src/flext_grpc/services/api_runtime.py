"""Runtime mixin used by the public gRPC API facade.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING, override

import flext_grpc
from flext_grpc import FlextGrpcServiceBase, FlextGrpcSettings, c, p

if TYPE_CHECKING:
    from collections.abc import Sequence

    from flext_grpc import t


class FlextGrpcApiRuntime(FlextGrpcServiceBase):
    """Runtime behavior composed by the public gRPC facade via MRO."""

    @staticmethod
    def create_channel(
        target: str,
        options: t.JsonMapping | None = None,
    ) -> p.Result[p.Grpc.Channel]:
        """Create typed channel entity from validated inputs.

        Args:
            target: gRPC server target address.
            options: Optional channel options mapping.

        Returns:
            The resulting ``p.Result[p.Grpc.Channel]``.

        """
        return flext_grpc.u.Grpc.create_channel_entity(
            target=target,
            options={} if options is None else options,
        )

    @staticmethod
    def create_client(
        target: str,
        options: t.JsonMapping | None = None,
    ) -> p.Result[p.Grpc.Client]:
        """Create typed client entity from validated inputs.

        Args:
            target: gRPC server target address.
            options: Optional client options mapping.

        Returns:
            The resulting ``p.Result[p.Grpc.Client]``.

        """
        return flext_grpc.u.Grpc.create_client_entity(
            target=target,
            options=options,
        )

    def create_complete_setup(
        self,
        host: str = c.Grpc.NETWORK_DEFAULT_HOST,
        port: int = c.Grpc.NETWORK_DEFAULT_GRPC_PORT,
        service_name: str = "DefaultService",
        methods: Sequence[str] | None = None,
    ) -> p.Result[p.Grpc.CompleteSetup]:
        """Complete setup using functional composition.

        Args:
            host: Server bind host address.
            port: Server listen port number.
            service_name: Name of the service definition to create.
            methods: RPC method names for the service; defaults to
                ``["HealthCheck"]``.

        Returns:
            The resulting ``p.Result[p.Grpc.CompleteSetup]``.

        """
        resolved_methods = ["HealthCheck"] if methods is None else methods
        target = f"{host}:{port}"

        server_result = self.create_server(host=host, port=port)
        if server_result.failure:
            return flext_grpc.r[p.Grpc.CompleteSetup].from_failure(server_result)

        client_result = self.create_client(target=target)
        if client_result.failure:
            return flext_grpc.r[p.Grpc.CompleteSetup].from_failure(client_result)

        service_result = self.create_service(
            name=service_name,
            methods=resolved_methods,
        )
        if service_result.failure:
            return flext_grpc.r[p.Grpc.CompleteSetup].from_failure(service_result)

        return flext_grpc.r[p.Grpc.CompleteSetup].ok(
            flext_grpc.m.Grpc.CompleteSetup(
                server=flext_grpc.m.Grpc.Server.model_validate(
                    server_result.value, from_attributes=True
                ),
                client=flext_grpc.m.Grpc.Client.model_validate(
                    client_result.value, from_attributes=True
                ),
                service=flext_grpc.m.Grpc.Service.model_validate(
                    service_result.value, from_attributes=True
                ),
                target=target,
            ),
        )

    @staticmethod
    def create_server(
        host: str = c.Grpc.NETWORK_DEFAULT_HOST,
        port: int = c.Grpc.NETWORK_DEFAULT_GRPC_PORT,
        max_workers: int = c.Grpc.SERVICE_DEFAULT_MAX_WORKERS,
    ) -> p.Result[p.Grpc.Server]:
        """Create typed server entity from validated inputs.

        Args:
            host: Server bind host address.
            port: Server listen port number.
            max_workers: Maximum worker threads for request handling.

        Returns:
            The resulting ``p.Result[p.Grpc.Server]``.

        """
        return flext_grpc.u.Grpc.create_server_entity(
            host=host,
            port=port,
            max_workers=max_workers,
        )

    @staticmethod
    def create_service(
        name: str,
        methods: Sequence[str] | None = None,
    ) -> p.Result[p.Grpc.Service]:
        """Create typed service entity from validated inputs.

        Args:
            name: Service name identifier.
            methods: Optional RPC method names; defaults to an empty set.

        Returns:
            The resulting ``p.Result[p.Grpc.Service]``.

        """
        return flext_grpc.u.Grpc.create_service_entity(
            name=name,
            methods=[] if methods is None else methods,
        )

    @override
    def execute(self) -> p.Result[FlextGrpcSettings]:
        """Execute main facade operation.

        Returns:
            The resulting ``p.Result[FlextGrpcSettings]``.

        """
        return flext_grpc.r[FlextGrpcSettings].ok(self.grpc_config)

    def execute_operation(
        self,
        request: p.Grpc.OperationExecutionRequest,
    ) -> p.Result[FlextGrpcSettings]:
        """Execute operation with validation, timeout, retry, and monitoring.

        Args:
            request: Operation execution request naming the operation and
                its keyword arguments.

        Returns:
            The resulting ``p.Result[FlextGrpcSettings]``.

        """
        kwargs = request.keyword_arguments
        match request.operation_name:
            case "connect_client":
                target = kwargs.get("target")
                if not isinstance(target, str):
                    return flext_grpc.r[FlextGrpcSettings].fail(
                        "connect_client requires string target",
                    )
                result = self.create_client(target=target)
            case _:
                return flext_grpc.r[FlextGrpcSettings].fail(
                    f"Unknown operation: {request.operation_name}",
                )
        if result.failure:
            return flext_grpc.r[FlextGrpcSettings].from_failure(result)
        return flext_grpc.r[FlextGrpcSettings].ok(self.grpc_config)

    @staticmethod
    def parse_address(address: str) -> p.Result[tuple[str, int]]:
        """Parse gRPC address string.

        Args:
            address: Address in the form ``host:port``.

        Returns:
            The resulting ``p.Result[tuple[str, int]]``.

        """
        if not flext_grpc.u.Grpc.validate_target(address):
            return flext_grpc.r[tuple[str, int]].fail(f"Invalid address: {address}")
        return flext_grpc.r[tuple[str, int]].ok(flext_grpc.u.Grpc.parse_target(address))

    @staticmethod
    def validate_target(target: str) -> bool:
        """Validate gRPC target string.

        Args:
            target: Target address candidate.

        Returns:
            The resulting ``bool``.

        """
        return flext_grpc.u.Grpc.validate_target(target)


__all__: list[str] = ["FlextGrpcApiRuntime"]
