"""Behavioral tests for public gRPC service components.

Every test asserts observable public contract: ``r[T]`` outcomes, public model
state, and documented edge-case behavior. No private attribute access, no
internal-collaborator spying, no line-coverage pokes.

Copyright (c) 2026 FLEXT Team. All rights reserved.
tests/unit/test_services
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import time
from socket import AF_INET, SOCK_STREAM, socket
from threading import Event, Thread
from typing import TYPE_CHECKING

from flext_infra import FlextInfraTestRunner

from tests import FlextGrpc, FlextGrpcSettings, api, c, m, t, tm, u

if TYPE_CHECKING:
    from tests import FlextGrpcConnectionPoolImpl, FlextGrpcMetricsCollectorImpl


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

            server = tm.ok(grpc_facade.create_server(host="127.0.0.1", port=port))
            started_server = tm.ok(grpc_facade.start_server(server))
            try:
                client = tm.ok(grpc_facade.connect_client(f"127.0.0.1:{port}"))
                try:
                    echo = tm.ok(
                        grpc_facade.make_call(
                            client,
                            c.Grpc.ServiceMethod.ECHO.value,
                            {"message": "flext-round-trip"},
                        ),
                    )
                    tm.that(echo.values["message"], eq="flext-round-trip")
                    tm.that(echo.values["server_id"], eq=f"127.0.0.1:{port}")

                    health = tm.ok(
                        grpc_facade.make_call(
                            client,
                            c.Grpc.ServiceMethod.HEALTH_CHECK.value,
                            {"service": "FlextGrpcService"},
                        ),
                    )
                    tm.that(health.values["status"], eq="SERVING")
                finally:
                    tm.ok(grpc_facade.disconnect_client(client))
            finally:
                tm.ok(grpc_facade.stop_server(started_server))

    @staticmethod
    @FlextInfraTestRunner.nodes.mark.parametrize("source", ["instance", "overrides"])
    def test_injected_settings_reach_the_call_deadline(
        source: str,
        slow_server: str,
    ) -> None:
        """A call to a slow handler expires at the composed timeout."""
        timeout = 0.2
        facade = (
            FlextGrpc(
                runtime_settings=FlextGrpcSettings.model_validate(
                    {"Grpc": {"timeout": timeout}},
                ),
            )
            if source == "instance"
            else FlextGrpc(settings_overrides={"Grpc": {"timeout": timeout}})
        )
        tm.that(facade.grpc_config.Grpc.timeout, eq=timeout)
        client = tm.ok(facade.connect_client(slow_server))
        try:
            for method, request in (
                (c.Grpc.ServiceMethod.ECHO, {"message": "x"}),
                (c.Grpc.ServiceMethod.HEALTH_CHECK, {"service": "x"}),
            ):
                tm.fail(
                    facade.make_call(client, method.value, request),
                    has="DEADLINE_EXCEEDED",
                )
        finally:
            tm.ok(facade.disconnect_client(client))

    @staticmethod
    def test_settings_of_another_type_are_refused() -> None:
        """Foreign settings fail loudly instead of falling back to defaults."""
        facade = FlextGrpc(runtime_settings=api().settings)
        with FlextInfraTestRunner.nodes.raises(TypeError, match="FlextGrpcSettings"):
            _ = facade.grpc_config

    @staticmethod
    def test_unary_call_without_timeout_still_answers(grpc_facade: FlextGrpc) -> None:
        """A caller written before the ``timeout`` keyword keeps working."""
        with socket(AF_INET, SOCK_STREAM) as available_port:
            available_port.bind(("127.0.0.1", 0))
            port = available_port.getsockname()[1]
        server = tm.ok(grpc_facade.create_server(host="127.0.0.1", port=port))
        started = tm.ok(grpc_facade.start_server(server))
        try:
            channel = tm.ok(u.Grpc.open_insecure_channel(f"127.0.0.1:{port}"))
            try:
                reply = tm.ok(
                    u.Grpc.invoke_unary(
                        channel,
                        c.Grpc.ServiceMethod.ECHO,
                        m.Grpc.EchoRequest(message="legacy"),
                        m.Grpc.EchoResponse,
                    ),
                )
                tm.that(reply.message, eq="legacy")
            finally:
                channel.close()
        finally:
            tm.ok(grpc_facade.stop_server(started))

    # -- Facade: create_stream -------------------------------------------

    @staticmethod
    @FlextInfraTestRunner.nodes.mark.parametrize(
        ("method_name", "send_count"),
        [("test_method", c.Grpc.STREAMING_DEFAULT_BUFFER_SIZE + 2), ("to_close", 0)],
    )
    def test_create_stream_succeeds_and_carries_method_name(
        grpc_facade: FlextGrpc,
        method_name: str,
        send_count: int,
    ) -> None:
        """The created stream retains its buffer until public closure."""
        stream = tm.ok(grpc_facade.create_stream(method_name=method_name))
        tm.that(stream.method_name, eq=method_name)
        for count in range(1, send_count + 1):
            sent = tm.ok(grpc_facade.send_data(stream, None))
            tm.that(
                sent.values["buffer_size"],
                eq=min(count, c.Grpc.STREAMING_DEFAULT_BUFFER_SIZE),
            )
        tm.ok(tm.ok(grpc_facade.close_stream(stream)) is stream)
        tm.that(stream.method_name, eq=method_name)
        tm.fail(grpc_facade.send_data(stream, None))

    @staticmethod
    def test_create_stream_defaults_are_applied(grpc_facade: FlextGrpc) -> None:
        """create_stream applies documented defaults when no args are passed."""
        stream = tm.ok(grpc_facade.create_stream())

        tm.that(stream.method_name, eq="DefaultMethod")
        tm.that(stream.stream_type.value, eq="unary")

    # -- Facade: execute --------------------------------------------------

    @staticmethod
    def test_execute_returns_configured_settings(grpc_facade: FlextGrpc) -> None:
        """Execute succeeds and yields the facade's settings object."""
        tm.that(tm.ok(grpc_facade.execute()), none=False)

    # -- Facade: connect_client ------------------------------------------

    @staticmethod
    def test_connect_client_fails_fast_for_unreachable_target(
        grpc_facade: FlextGrpc,
    ) -> None:
        """Connecting to an unreachable target yields a failure with an error."""
        result = grpc_facade.connect_client("127.0.0.1:1")

        tm.fail(result)
        tm.that(result.error, truth=True)

    # -- Facade: validate_target -----------------------------------------

    @staticmethod
    @FlextInfraTestRunner.nodes.mark.parametrize(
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
        tm.that(
            grpc_facade.validate_target(target),
            where=lambda value: value is expected,
        )

    # -- Facade: parse_address -------------------------------------------

    @staticmethod
    def test_parse_address_splits_host_and_port(grpc_facade: FlextGrpc) -> None:
        """parse_address returns the (host, port) tuple for a valid address."""
        tm.that(
            tm.ok(grpc_facade.parse_address("localhost:50051")),
            eq=("localhost", 50051),
        )

    @staticmethod
    @FlextInfraTestRunner.nodes.mark.parametrize("address", ["host", "bad:x", ""])
    def test_parse_address_fails_for_malformed_input(
        grpc_facade: FlextGrpc,
        address: str,
    ) -> None:
        """parse_address fails with a descriptive error for malformed input."""
        result = grpc_facade.parse_address(address)

        tm.fail(result)
        tm.that((result.error or ""), has="Invalid address")

    # -- ConnectionPool ---------------------------------------------------

    @staticmethod
    def test_connection_pool_cleanup_succeeds_when_empty(
        connection_pool: FlextGrpcConnectionPoolImpl,
    ) -> None:
        """Cleanup succeeds and reports True even with no active channels."""
        tm.ok(tm.ok(connection_pool.cleanup()))

    @staticmethod
    def test_connection_pool_acquire_on_empty_pool_fails_not_found(
        connection_pool: FlextGrpcConnectionPoolImpl,
    ) -> None:
        """Acquire on an empty pool fails with a not-found error code."""
        result = connection_pool.acquire()

        tm.fail(result)
        tm.that(result.error_code, eq="NOT_FOUND_ERROR")

    @staticmethod
    def test_connection_pool_cleanup_is_idempotent(
        connection_pool: FlextGrpcConnectionPoolImpl,
    ) -> None:
        """Repeated cleanup calls keep succeeding (idempotent invariant)."""
        tm.ok(connection_pool.cleanup())
        tm.ok(connection_pool.cleanup())

    # -- MetricsCollector -------------------------------------------------

    @staticmethod
    def test_metrics_record_then_retrieve_roundtrip(
        metrics_collector: FlextGrpcMetricsCollectorImpl,
    ) -> None:
        """A recorded metric is retrievable by key and exposed in the payload."""
        metrics_collector.record_metric("test_key", "test_value")

        tm.that(metrics_collector.metric("test_key"), eq="test_value")
        payload = metrics_collector.all_metrics()
        tm.that(payload.values["test_key"], eq="test_value")

    @staticmethod
    def test_metrics_unknown_key_returns_none(
        metrics_collector: FlextGrpcMetricsCollectorImpl,
    ) -> None:
        """Retrieving an unrecorded key returns None."""
        tm.that(metrics_collector.metric("absent"), none=True)

    @staticmethod
    @FlextInfraTestRunner.nodes.mark.parametrize(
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

        tm.that(metrics_collector.metric("k"), eq=expected)

    @staticmethod
    def test_metrics_all_metrics_returns_independent_snapshot(
        metrics_collector: FlextGrpcMetricsCollectorImpl,
    ) -> None:
        """all_metrics returns a snapshot that later records do not mutate."""
        metrics_collector.record_metric("first", c.ParserBooleanToken.ONE)
        snapshot = metrics_collector.all_metrics()

        metrics_collector.record_metric("second", "2")

        tm.that(snapshot.values, lacks="second")
        tm.that(snapshot.values["first"], eq=c.ParserBooleanToken.ONE)
