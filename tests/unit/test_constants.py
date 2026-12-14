"""Behavioral tests for the flext_grpc.constants public contract.

Exercises the observable contract of ``FlextGrpcConstants.Grpc``: the
published constant values, their invariants (ordering / range validity),
the ``StrEnum`` members, the enum-derived frozensets, and the compiled
regex patterns' match behavior.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import flext_infra

import tests
from tests import c

Grpc = c.Grpc


class TestsFlextGrpcConstantsUnit:
    """Public-contract tests for FlextGrpcConstants."""

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("name", "expected"),
        [
            ("NETWORK_DEFAULT_HOST", "127.0.0.1"),
            ("NETWORK_DEFAULT_GRPC_PORT", 50051),
            ("SERVICE_DEFAULT_MAX_WORKERS", 10),
            ("VALIDATION_ADDRESS_PARTS_COUNT", 2),
            ("CLIENT_STREAMING_BUFFER_THRESHOLD", 10),
            ("SERVER_STREAMING_BATCH_SIZE", 100),
            ("BIDIRECTIONAL_STREAMING_QUEUE_SIZE", 1000),
        ],
    )
    def test_published_constant_values(name: str, expected: str | int) -> None:
        """Each published constant exposes its contracted value."""
        tests.tm.that(getattr(Grpc, name), eq=expected)

    @staticmethod
    def test_port_bounds_are_ordered() -> None:
        """The core port bounds stay strictly ordered through the facade MRO."""
        tests.tm.that(c.MIN_PORT < c.MAX_PORT, truth=True)

    @staticmethod
    def test_default_grpc_port_within_valid_port_range() -> None:
        """The default port is a valid TCP port within the declared range."""
        tests.tm.that(c.MIN_PORT <= Grpc.NETWORK_DEFAULT_GRPC_PORT, truth=True)
        tests.tm.that(Grpc.NETWORK_DEFAULT_GRPC_PORT <= c.MAX_PORT, truth=True)

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "host",
        ["127.0.0.1", "localhost", "grpc-server", "example.com"],
    )
    def test_host_pattern_accepts_valid_hosts(host: str) -> None:
        """The compiled host pattern matches syntactically valid hosts."""
        tests.tm.that(Grpc.NETWORK_HOST_RE.match(host), none=False)

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "host",
        ["bad host", "under_score!", "with/slash", "colon:port"],
    )
    def test_host_pattern_rejects_invalid_hosts(host: str) -> None:
        """The compiled host pattern rejects hosts with illegal characters."""
        tests.tm.that(Grpc.NETWORK_HOST_RE.match(host), none=True)

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("text", "expected_group"),
        [("Version 1.2.3", "1.2.3"), ("version 4.5.6 build", "4.5.6")],
    )
    def test_version_pattern_captures_semver(
        text: str,
        expected_group: str,
    ) -> None:
        """The version pattern extracts the semantic version, case-insensitively."""
        match = tests.tm.not_none(Grpc.VALIDATION_VERSION_RE.search(text))
        tests.tm.that(match.group(1), eq=expected_group)

    @staticmethod
    def test_version_pattern_returns_none_without_version() -> None:
        """The version pattern yields no match when no version is present."""
        tests.tm.that(Grpc.VALIDATION_VERSION_RE.search("no digits here"), none=True)

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("member", "value"),
        [
            (Grpc.ChannelState.IDLE, "idle"),
            (Grpc.ChannelState.READY, "ready"),
            (Grpc.ServerState.STOPPED, "stopped"),
            (Grpc.ServerState.RUNNING, "running"),
            (Grpc.GrpcOperations.UNARY, "unary"),
            (Grpc.ServiceMethod.ECHO, "Echo"),
            (Grpc.ServiceMethod.HEALTH_CHECK, "HealthCheck"),
            (Grpc.CompressionTypes.NONE, "none"),
        ],
    )
    def test_enum_members_expose_string_values(member: str, value: str) -> None:
        """Each StrEnum member equals its contracted string value."""
        tests.tm.that(member, eq=value)
        tests.tm.that(member, is_=str)

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("frozenset_attr", "enum_attr"),
        [
            ("CHANNEL_STATES", "ChannelState"),
            ("SERVER_STATES", "ServerState"),
            ("STREAM_TYPES", "GrpcOperations"),
        ],
    )
    def test_frozensets_derive_from_their_enums(
        frozenset_attr: str,
        enum_attr: str,
    ) -> None:
        """Each published frozenset equals the value set of its source enum."""
        collection = getattr(Grpc, frozenset_attr)
        enum = getattr(Grpc, enum_attr)
        tests.tm.that(collection, is_=frozenset)
        tests.tm.that(collection, eq={member.value for member in enum})

    @staticmethod
    def test_enum_values_are_unique() -> None:
        """@unique enums never expose duplicate values across their members."""
        for enum_name in ("ChannelState", "ServerState", "ServiceMethod"):
            enum = getattr(Grpc, enum_name)
            values = [member.value for member in enum]
            tests.tm.that(len(values), eq=len(set(values)))
