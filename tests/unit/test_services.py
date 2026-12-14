"""Behavioral tests for public gRPC service components.

Every test asserts observable public contract: ``r[T]`` outcomes, public model
state, and documented edge-case behavior. No private attribute access, no
internal-collaborator spying, no line-coverage pokes.

Copyright (c) 2026 FLEXT Team. All rights reserved.
tests/unit/test_services
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from socket import AF_INET, SOCK_STREAM, socket
from typing import TYPE_CHECKING

import flext_infra

import tests
from flext_grpc import FlextGrpc
from tests import c, t

if TYPE_CHECKING:
    from flext_grpc.services import (
        FlextGrpcConnectionPoolImpl,
        FlextGrpcMetricsCollectorImpl,
    )


class TestsFlextGrpcServices:
    """Public contract of FlextGrpc facade and its service components."""

    class TestsRuntimeRoundTrip:
        """Real grpcio round trips through the public facade."""

        @staticmethod
        def test_echo_and_health_round_trip(grpc_facade: FlextGrpc) -> None:
            """Serve and call both generated RPCs over a loopback channel."""
            with socket(AF_INET, SOCK_STREAM) as available_port:
                available_port.bind(("127.0.0.1", 0))
                port = available_port.getsockname()[1]

            server = tests.tm.ok(grpc_facade.create_server(host="127.0.0.1", port=port))
            started_server = tests.tm.ok(grpc_facade.start_server(server))
            try:
                client = tests.tm.ok(grpc_facade.connect_client(f"127.0.0.1:{port}"))
                try:
                    echo = tests.tm.ok(
                        grpc_facade.make_call(
                            client,
                            c.Grpc.ServiceMethod.ECHO.value,
                            {"message": "flext-round-trip"},
                        ),
                    )
                    tests.tm.that(echo.values["message"], eq="flext-round-trip")
                    tests.tm.that(echo.values["server_id"], eq=f"127.0.0.1:{port}")

                    health = tests.tm.ok(
                        grpc_facade.make_call(
                            client,
                            c.Grpc.ServiceMethod.HEALTH_CHECK.value,
                            {"service": "FlextGrpcService"},
                        ),
                    )
                    tests.tm.that(health.values["status"], eq="SERVING")
                finally:
                    tests.tm.ok(grpc_facade.disconnect_client(client))
            finally:
                tests.tm.ok(grpc_facade.stop_server(started_server))

    # -- Facade: create_stream -------------------------------------------

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("method_name", "send_count"),
        [("test_method", c.Grpc.STREAMING_DEFAULT_BUFFER_SIZE + 2), ("to_close", 0)],
    )
    def test_create_stream_succeeds_and_carries_method_name(
        grpc_facade: FlextGrpc,
        method_name: str,
        send_count: int,
    ) -> None:
        """The created stream retains its buffer until public closure."""
        stream = tests.tm.ok(grpc_facade.create_stream(method_name=method_name))
        tests.tm.that(stream.method_name, eq=method_name)
        for count in range(1, send_count + 1):
            sent = tests.tm.ok(grpc_facade.send_data(stream, None))
            tests.tm.that(
                sent.values["buffer_size"],
                eq=min(count, c.Grpc.STREAMING_DEFAULT_BUFFER_SIZE),
            )
        tests.tm.ok(tests.tm.ok(grpc_facade.close_stream(stream)) is stream)
        tests.tm.that(stream.method_name, eq=method_name)
        tests.tm.fail(grpc_facade.send_data(stream, None))

    @staticmethod
    def test_create_stream_defaults_are_applied(grpc_facade: FlextGrpc) -> None:
        """create_stream applies documented defaults when no args are passed."""
        stream = tests.tm.ok(grpc_facade.create_stream())

        tests.tm.that(stream.method_name, eq="DefaultMethod")
        tests.tm.that(stream.stream_type.value, eq="unary")

    # -- Facade: execute --------------------------------------------------

    @staticmethod
    def test_execute_returns_configured_settings(grpc_facade: FlextGrpc) -> None:
        """Execute succeeds and yields the facade's settings object."""
        tests.tm.that(tests.tm.ok(grpc_facade.execute()), none=False)

    # -- Facade: connect_client ------------------------------------------

    @staticmethod
    def test_connect_client_fails_fast_for_unreachable_target(
        grpc_facade: FlextGrpc,
    ) -> None:
        """Connecting to an unreachable target yields a failure with an error."""
        result = grpc_facade.connect_client("127.0.0.1:1")

        tests.tm.fail(result)
        tests.tm.that(result.error, truth=True)

    # -- Facade: validate_target -----------------------------------------

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("target", "expected"),
        [
            ("localhost:50051", True),
            ("127.0.0.1:1", True),
            ("host", False),
            ("", False),
            (" ", False),
            ("a:b", False),
            ("host:70000", False),
        ],
    )
    def test_validate_target_recognizes_host_port_form(
        grpc_facade: FlextGrpc,
        target: str,
        *,
        expected: bool,
    ) -> None:
        """validate_target accepts only well-formed host:port within range."""
        tests.tm.that(
            grpc_facade.validate_target(target),
            where=lambda value: value is expected,
        )

    # -- Facade: parse_address -------------------------------------------

    @staticmethod
    def test_parse_address_splits_host_and_port(grpc_facade: FlextGrpc) -> None:
        """parse_address returns the (host, port) tuple for a valid address."""
        tests.tm.that(
            tests.tm.ok(grpc_facade.parse_address("localhost:50051")),
            eq=("localhost", 50051),
        )

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "address", ["host", "bad:x", ""]
    )
    def test_parse_address_fails_for_malformed_input(
        grpc_facade: FlextGrpc,
        address: str,
    ) -> None:
        """parse_address fails with a descriptive error for malformed input."""
        result = grpc_facade.parse_address(address)

        tests.tm.fail(result)
        tests.tm.that((result.error or ""), has="Invalid address")

    # -- ConnectionPool ---------------------------------------------------

    @staticmethod
    def test_connection_pool_cleanup_succeeds_when_empty(
        connection_pool: FlextGrpcConnectionPoolImpl,
    ) -> None:
        """Cleanup succeeds and reports True even with no active channels."""
        tests.tm.ok(tests.tm.ok(connection_pool.cleanup()))

    @staticmethod
    def test_connection_pool_acquire_on_empty_pool_fails_not_found(
        connection_pool: FlextGrpcConnectionPoolImpl,
    ) -> None:
        """Acquire on an empty pool fails with a not-found error code."""
        result = connection_pool.acquire()

        tests.tm.fail(result)
        tests.tm.that(result.error_code, eq="NOT_FOUND_ERROR")

    @staticmethod
    def test_connection_pool_cleanup_is_idempotent(
        connection_pool: FlextGrpcConnectionPoolImpl,
    ) -> None:
        """Repeated cleanup calls keep succeeding (idempotent invariant)."""
        tests.tm.ok(connection_pool.cleanup())
        tests.tm.ok(connection_pool.cleanup())

    # -- MetricsCollector -------------------------------------------------

    @staticmethod
    def test_metrics_record_then_retrieve_roundtrip(
        metrics_collector: FlextGrpcMetricsCollectorImpl,
    ) -> None:
        """A recorded metric is retrievable by key and exposed in the payload."""
        metrics_collector.record_metric("test_key", "test_value")

        tests.tm.that(metrics_collector.metric("test_key"), eq="test_value")
        payload = metrics_collector.all_metrics()
        tests.tm.that(payload.values["test_key"], eq="test_value")

    @staticmethod
    def test_metrics_unknown_key_returns_none(
        metrics_collector: FlextGrpcMetricsCollectorImpl,
    ) -> None:
        """Retrieving an unrecorded key returns None."""
        tests.tm.that(metrics_collector.metric("absent"), none=True)

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("value", "expected"),
        [("v", "v"), (5, 5), (True, True), (None, ""), ([1, 2], "[1, 2]")],
    )
    def test_metrics_value_normalization(
        metrics_collector: FlextGrpcMetricsCollectorImpl,
        value: t.JsonValue | None,
        expected: t.JsonValue,
    ) -> None:
        """record_metric normalizes: None -> '', primitives pass, else str()."""
        metrics_collector.record_metric("k", value)

        tests.tm.that(metrics_collector.metric("k"), eq=expected)

    @staticmethod
    def test_metrics_all_metrics_returns_independent_snapshot(
        metrics_collector: FlextGrpcMetricsCollectorImpl,
    ) -> None:
        """all_metrics returns a snapshot that later records do not mutate."""
        metrics_collector.record_metric("first", c.ParserBooleanToken.ONE)
        snapshot = metrics_collector.all_metrics()

        metrics_collector.record_metric("second", "2")

        tests.tm.that(snapshot.values, lacks="second")
        tests.tm.that(snapshot.values["first"], eq=c.ParserBooleanToken.ONE)
