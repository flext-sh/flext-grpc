"""Tests for flext_grpc.api module.

Copyright (c) 2026 FLEXT Team. All rights reserved.
tests/unit/test_api
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from datetime import UTC, datetime

import flext_infra

import flext_grpc
import tests
from tests import c, p, t


class TestsFlextGrpcApi:
    """Test cases for FlextGrpc class."""

    @staticmethod
    def test_init() -> None:
        """Test FlextGrpc initialization."""
        tests.tm.that(flext_grpc.FlextGrpc(), none=False)

    @staticmethod
    def test_init_with_config() -> None:
        """Test FlextGrpc initialization with settings."""
        tests.tm.that(
            flext_grpc.FlextGrpc().grpc_config, is_=flext_grpc.FlextGrpcSettings
        )
        tests.tm.that(
            flext_grpc.FlextGrpcSettings.model_validate({}),
            eq=flext_grpc.FlextGrpcSettings.model_validate({}),
        )

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("host", "port"),
        [("localhost", 50051), ("127.0.0.1", 8080)],
    )
    def test_create_server(host: str, port: int) -> None:
        """Test server creation across canonical address shapes."""
        server: p.Grpc.Server = tests.tm.ok(
            flext_grpc.FlextGrpc().create_server(host=host, port=port)
        )
        tests.tm.that(server.host, eq=host)
        tests.tm.that(server.port, eq=port)

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "target", ["localhost:50051", "127.0.0.1:8080"]
    )
    def test_create_client(target: str) -> None:
        """Test client creation across canonical address shapes."""
        client: p.Grpc.Client = tests.tm.ok(
            flext_grpc.FlextGrpc().create_client(target=target)
        )
        channel = tests.tm.not_none(client.channel)
        tests.tm.that(channel.target, eq=target)

    @staticmethod
    def test_create_stream() -> None:
        """Test stream creation."""
        stream: p.Grpc.GrpcStream = tests.tm.ok(
            flext_grpc.FlextGrpc().create_stream(
                method_name="test_method", stream_type="unary"
            ),
        )
        tests.tm.that(stream.method_name, eq="test_method")
        tests.tm.that(stream.stream_type, eq="unary")

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "target", ["localhost:50051"], ids=["valid"]
    )
    def test_validate_target_valid(target: str) -> None:
        """Valid targets pass validation."""
        tests.tm.ok(flext_grpc.FlextGrpc().validate_target(target))

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "target",
        ["", "no_port", "localhost", ":50051", "localhost:99999", "invalid"],
    )
    def test_validate_target_invalid(target: str) -> None:
        """Invalid targets fail validation."""
        tests.tm.fail(flext_grpc.FlextGrpc().validate_target(target))

    @staticmethod
    def test_parse_address() -> None:
        """Test address parsing."""
        parsed: tuple[str, int] = tests.tm.ok(
            flext_grpc.FlextGrpc().parse_address("localhost:50051")
        )
        host, port = parsed
        tests.tm.that(host, eq="localhost")
        tests.tm.that(port, eq=50051)

    @staticmethod
    def test_parse_address_invalid() -> None:
        """Test address parsing with invalid addresses."""
        tests.tm.fail(
            flext_grpc.FlextGrpc().parse_address("invalid_address"),
            has="Invalid address",
        )

    @staticmethod
    def test_create_channel() -> None:
        """Test channel creation."""
        channel: p.Grpc.Channel = tests.tm.ok(
            flext_grpc.FlextGrpc().create_channel(target="localhost:50051"),
        )
        tests.tm.that(channel.target, eq="localhost:50051")
        tests.tm.that(channel.state, eq="idle")

    @staticmethod
    def test_create_channel_with_options() -> None:
        """Test channel creation with custom options."""
        options: t.JsonMapping | None = {"timeout": 30, "compression": "gzip"}
        channel: p.Grpc.Channel = tests.tm.ok(
            flext_grpc.FlextGrpc().create_channel(
                target="localhost:50051", options=options
            ),
        )
        tests.tm.that(channel.options, eq=options)

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "name", ["TestService", "DefaultService"]
    )
    def test_create_service(name: str) -> None:
        """Test service creation across method shapes."""
        methods = (
            ["method1", "method2"] if name == "TestService" else ["default_method"]
        )
        service: p.Grpc.Service = tests.tm.ok(
            flext_grpc.FlextGrpc().create_service(name=name, methods=methods),
        )
        tests.tm.that(service.name, eq=name)
        tests.tm.that(service.methods, eq=methods)

    @staticmethod
    def test_execute_method() -> None:
        """Test execute method."""
        tests.tm.ok(flext_grpc.FlextGrpc().execute(), is_=flext_grpc.FlextGrpcSettings)

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "entity_type",
        ["server", "client", "channel", "service", c.ProcessingMode.STREAM],
    )
    def test_validate_entity_type_accepts(entity_type: t.Grpc.EntityKind) -> None:
        """OperationSpec accepts every canonical entity_type literal."""
        spec = tests.m.Grpc.OperationSpec(
            name="op",
            entity_type=entity_type,
            method_name=None,
            parameters={},
        )
        tests.tm.that(spec.entity_type, eq=entity_type)

    @staticmethod
    def test_validate_entity_type_rejects_invalid() -> None:
        """OperationSpec rejects unknown entity_type values."""
        with flext_infra.FlextInfraTestRunner.nodes.raises(tests.m.ValidationError):
            tests.m.Grpc.OperationSpec.model_validate({
                "name": "op",
                "entity_type": "invalid",
            })

    @staticmethod
    def test_request_creation() -> None:
        """Test request creation."""
        operation = tests.m.Grpc.OperationSpec(
            name="test_operation",
            entity_type="server",
            method_name=None,
            parameters={},
        )
        request = tests.m.Grpc.Request(
            operation=operation,
            entity=None,
            data={"value": "test"},
        )
        tests.tm.that(request.data, eq={"value": "test"})
        tests.tm.that(request.operation.name, eq="test_operation")
        tests.tm.ok(request.valid)

    @staticmethod
    def test_response_creation() -> None:
        """Test response creation."""
        data = tests.m.Grpc.StreamInfo(
            stream_id="stream-1",
            stream_type="unary",
            target="localhost:50051",
            created_at=datetime.now(UTC),
            total_requests_sent=0,
            average_latency_ms=0.0,
            error_count=0,
        )
        response = tests.m.Grpc.Response(
            success=True, data=data, error=None, metadata={}
        )
        tests.tm.that(response.data, eq=data)
        tests.tm.ok(response.success)
        tests.tm.fail(response.has_error)
