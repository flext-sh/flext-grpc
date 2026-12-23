"""Behavioral tests for the flext_grpc utilities public contract.

These tests exercise only the observable public behavior of
``FlextGrpcUtilities.Grpc`` (exposed here via the ``u`` test facade):
return values, ``r[T]`` outcomes, raised exceptions and public model
state. No private attributes, internal collaborators or implementation
details are inspected.

Copyright (c) 2026 FLEXT Team. All rights reserved.
tests/unit/test_utilities
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import runpy
from collections.abc import Callable
from pathlib import Path

import flext_infra

import tests
from tests import EchoRequest, EchoResponse, HealthRequest, HealthResponse, p, tm, u


class TestsFlextGrpcUtilitiesUnit:
    """Public-contract behavior of the gRPC utility namespace."""

    # ------------------------------------------------------------------
    # Facade instantiation
    # ------------------------------------------------------------------

    @staticmethod
    def test_facade_exposes_grpc_namespace() -> None:
        # Coord-note (settings/facade lane): the utilities facade is a namespace,
        # not a bare-instantiable object (FlextUtilitiesLogging now requires name);
        # assert the real contract — the Grpc namespace + its static helpers exist.
        """The utilities facade exposes a usable ``Grpc`` helper namespace."""
        tests.tm.that(u.Grpc, none=False)
        tests.tm.ok(callable(u.Grpc.parse_address))

    # ------------------------------------------------------------------
    # parse_address / parse_target
    # ------------------------------------------------------------------

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("address", "expected_host", "expected_port"),
        [
            ("localhost:50051", "localhost", 50051),
            ("127.0.0.1:1", "127.0.0.1", 1),
            ("example.com:65535", "example.com", 65535),
        ],
    )
    def test_parse_address_returns_host_and_int_port(
        address: str,
        expected_host: str,
        expected_port: int,
    ) -> None:
        """A valid address parses into a (host, int-port) pair."""
        host, port = u.Grpc.parse_address(address)
        tests.tm.that(host, eq=expected_host)
        tests.tm.that(port, eq=expected_port)
        tests.tm.that(port, is_=int)

    @staticmethod
    def test_parse_address_matches_parse_target() -> None:
        """parse_address and parse_target agree on the same valid input."""
        tests.tm.that(
            u.Grpc.parse_address("localhost:50051"),
            eq=u.Grpc.parse_target("localhost:50051"),
        )

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "bad_address",
        ["nocolon", "", "host:", ":50051", "host:notaport", "host:0"],
    )
    def test_parse_address_rejects_invalid_target(bad_address: str) -> None:
        """Parsing an invalid target raises ValueError naming the target."""
        with flext_infra.FlextInfraTestRunner.nodes.raises(
            ValueError, match="Invalid gRPC target"
        ):
            u.Grpc.parse_address(bad_address)

    @staticmethod
    def test_format_then_parse_is_round_trip() -> None:
        """format_address and parse_address are inverse operations."""
        formatted = u.Grpc.format_address("localhost", 50051)
        tests.tm.that(u.Grpc.parse_address(formatted), eq=("localhost", 50051))

    # ------------------------------------------------------------------
    # validate_target
    # ------------------------------------------------------------------

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("target", "expected"),
        [
            ("localhost:50051", True),
            ("127.0.0.1:1", True),
            ("host:65535", True),
            ("host:65536", False),
            ("host:0", False),
            ("host:", False),
            (":50051", False),
            ("nocolon", False),
            ("", False),
        ],
    )
    def test_validate_target_reflects_host_port_validity(
        target: str,
        *,
        expected: bool,
    ) -> None:
        """validate_target accepts only well-formed host:port strings."""
        tests.tm.that(u.Grpc.validate_target(target), eq=expected)

    # ------------------------------------------------------------------
    # validate_port / validate_host
    # ------------------------------------------------------------------

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("port", "expected"),
        [
            (1, True),
            (50051, True),
            (65535, True),
            (0, False),
            (65536, False),
            (-1, False),
        ],
    )
    def test_validate_port_enforces_inclusive_range(
        port: int,
        *,
        expected: bool,
    ) -> None:
        """Ports are valid only within the inclusive 1..65535 range."""
        tests.tm.that(u.Grpc.validate_port(port), eq=expected)

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("host", "expected"),
        [("localhost", True), ("127.0.0.1", True), ("", False), ("   ", False)],
    )
    def test_validate_host_requires_non_blank(host: str, *, expected: bool) -> None:
        """A host is valid only when it is non-empty after stripping."""
        tests.tm.that(u.Grpc.validate_host(host), eq=expected)

    # ------------------------------------------------------------------
    # format_address
    # ------------------------------------------------------------------

    @staticmethod
    def test_format_address_joins_host_and_port() -> None:
        """format_address renders the canonical host:port form."""
        tests.tm.that(u.Grpc.format_address("localhost", 50051), eq="localhost:50051")

    # ------------------------------------------------------------------
    # channel_state_name / server_state_name
    # ------------------------------------------------------------------

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("normalizer", "state", "expected"),
        [
            (u.Grpc.channel_state_name, "ready", "ready"),
            (u.Grpc.channel_state_name, "IDLE", "idle"),
            (u.Grpc.channel_state_name, "Ready", "ready"),
            (u.Grpc.channel_state_name, "bogus", "unknown"),
            (u.Grpc.server_state_name, "running", "running"),
            (u.Grpc.server_state_name, "STOPPED", "stopped"),
            (u.Grpc.server_state_name, "Starting", "starting"),
            (u.Grpc.server_state_name, "nope", "unknown"),
        ],
    )
    def test_state_name_normalizes_known_states(
        normalizer: Callable[[str], str],
        state: str,
        expected: str,
    ) -> None:
        """Known states normalize to lowercase; others map to unknown."""
        tests.tm.that(normalizer(state), eq=expected)

    # ------------------------------------------------------------------
    # system_info
    # ------------------------------------------------------------------

    @staticmethod
    def test_system_info_exposes_network_defaults_and_states() -> None:
        """system_info returns the documented public configuration mapping."""
        info = u.Grpc.system_info()
        tests.tm.that(info, is_=dict)
        tests.tm.that(
            info,
            keys=[
                "default_host",
                "default_port",
                "min_port",
                "max_port",
                "channel_states",
                "server_states",
            ],
        )
        tests.tm.that(info["min_port"], eq=1)
        tests.tm.that(info["max_port"], eq=65535)

    # ------------------------------------------------------------------
    # Entity factories — success paths (r[T] outcomes + public state)
    # ------------------------------------------------------------------

    @staticmethod
    def test_create_channel_entity_carries_target() -> None:
        """A created channel entity exposes the requested target."""
        channel: p.Grpc.Channel = tests.tm.ok(
            u.Grpc.create_channel_entity("localhost:50051")
        )
        tests.tm.that(channel.target, eq="localhost:50051")

    @staticmethod
    def test_create_client_entity_wraps_channel_with_target() -> None:
        """A created client entity is backed by a channel on the same target."""
        client: p.Grpc.Client = tests.tm.ok(
            u.Grpc.create_client_entity("localhost:50051")
        )
        channel = tests.tm.not_none(client.channel)
        tests.tm.that(channel.target, eq="localhost:50051")

    @staticmethod
    def test_create_server_entity_carries_host_and_port() -> None:
        """A created server entity exposes the requested host and port."""
        server: p.Grpc.Server = tests.tm.ok(
            u.Grpc.create_server_entity("localhost", 50051)
        )
        tests.tm.that(server.host, eq="localhost")
        tests.tm.that(server.port, eq=50051)

    @staticmethod
    def test_create_service_entity_defaults_to_minimal_method_set() -> None:
        """A service created without methods gets a minimal valid method set."""
        service: p.Grpc.Service = tests.tm.ok(
            u.Grpc.create_service_entity("TestService")
        )
        tests.tm.that(service.name, eq="TestService")
        tests.tm.that(service.methods, empty=False)

    @staticmethod
    def test_create_service_entity_preserves_supplied_methods() -> None:
        """Explicit methods are preserved on the created service entity."""
        service: p.Grpc.Service = tests.tm.ok(
            u.Grpc.create_service_entity("Svc", methods=["A", "B"]),
        )
        tests.tm.that(service.methods, eq=["A", "B"])

    @staticmethod
    def test_create_stream_entity_carries_method_and_type() -> None:
        """A created stream entity exposes its method name and stream type."""
        stream: p.Grpc.GrpcStream = tests.tm.ok(
            u.Grpc.create_stream_entity("test_method", "unary"),
        )
        tests.tm.that(stream.method_name, eq="test_method")
        tests.tm.that(stream.stream_type, eq="unary")

    # ------------------------------------------------------------------
    # Entity factories — error paths
    # ------------------------------------------------------------------

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize("bad_port", [0, 65536])
    def test_create_server_entity_rejects_out_of_range_port(
        bad_port: int,
    ) -> None:
        """An out-of-range port yields a failed result (not an invented entity)."""
        tests.tm.fail(u.Grpc.create_server_entity("localhost", bad_port))

    @staticmethod
    def test_create_stream_entity_rejects_unknown_stream_type() -> None:
        """An unsupported stream type raises ValueError from the enum contract."""
        with flext_infra.FlextInfraTestRunner.nodes.raises(
            ValueError, match="GrpcOperations"
        ):
            u.Grpc.create_stream_entity("m", "server_streaming")

    # ------------------------------------------------------------------
    # Wire-schema generation
    # ------------------------------------------------------------------

    @staticmethod
    def test_generated_service_binds_the_published_messages(tmp_path: Path) -> None:
        """The emitted surface runs on the message classes the package publishes."""
        for destination, content in tm.ok(u.Grpc.generate()):
            (tmp_path / destination.name).write_text(content, encoding="utf-8")

        surface = runpy.run_path(str(tmp_path / "flext_pb2_grpc.py"))

        published = (EchoRequest, EchoResponse, HealthRequest, HealthResponse)
        for message in published:
            tm.that(surface.get(message.DESCRIPTOR.name) is message, eq=True)
