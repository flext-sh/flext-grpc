"""Behavioral tests for the flext_grpc gRPC target contract.

Exercises the public ``FlextGrpcUtilities.Grpc`` target helpers through their
observable contract only: return values of ``validate_target`` (bool) and
``parse_target`` (``tuple[str, int]`` or a raised ``ValueError``).

Copyright (c) 2026 FLEXT Team. All rights reserved.
tests/unit/test_typings
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import flext_infra

import tests


class TestsFlextGrpcTypesUnit:
    """Behavioral contract for the gRPC ``host:port`` target helpers."""

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "target",
        [
            "localhost:50051",
            "127.0.0.1:8080",
            "my-service.com:443",
            "service.domain.com:443",
        ],
    )
    def test_validate_target_accepts_wellformed_host_port(target: str) -> None:
        """A syntactically valid host:port with an in-range port validates true."""
        tests.tm.ok(tests.u.Grpc.validate_target(target))

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "target",
        [
            "",
            "invalid",
            "localhost",
            ":50051",
            "localhost:",
            "invalid@host:50051",
            "localhost:0",
            "localhost:65536",
            "localhost:99999",
        ],
    )
    def test_validate_target_rejects_malformed_or_out_of_range(
        target: str,
    ) -> None:
        """Missing host/port, bad host chars, or out-of-range ports validate false."""
        tests.tm.fail(tests.u.Grpc.validate_target(target))

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("target", "expected"),
        [
            ("localhost:50051", ("localhost", 50051)),
            ("127.0.0.1:8080", ("127.0.0.1", 8080)),
            ("service.domain.com:443", ("service.domain.com", 443)),
        ],
    )
    def test_parse_target_splits_into_host_and_int_port(
        target: str, expected: tuple[str, ...]
    ) -> None:
        """Parsing a valid target yields the host string and integer port."""
        tests.tm.that(tests.u.Grpc.parse_target(target), eq=expected)

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "target",
        ["invalid", "", "localhost", ":50051", "localhost:99999"],
    )
    def test_parse_target_raises_value_error_on_invalid(target: str) -> None:
        """Parsing a target that fails validation raises ``ValueError``."""
        with flext_infra.FlextInfraTestRunner.nodes.raises(
            ValueError, match="Invalid gRPC target"
        ):
            tests.u.Grpc.parse_target(target)

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "target",
        ["localhost:50051", "127.0.0.1:8080", "invalid", "localhost:99999", ""],
    )
    def test_parse_target_succeeds_iff_validate_target_true(target: str) -> None:
        """Invariant: ``parse_target`` returns cleanly iff validation passes."""
        is_valid = tests.u.Grpc.validate_target(target)
        if is_valid:
            host, port = tests.u.Grpc.parse_target(target)
            tests.tm.that(f"{host}:{port}", eq=target)
        else:
            with flext_infra.FlextInfraTestRunner.nodes.raises(
                ValueError, match="Invalid gRPC target"
            ):
                tests.u.Grpc.parse_target(target)
