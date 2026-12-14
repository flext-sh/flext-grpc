"""Behavioral tests for the flext-grpc protocol contracts.

These tests assert the OBSERVABLE contract of the runtime-checkable
``p.Grpc.*`` protocols: what ``typing.is_protocol`` reports, and how
``isinstance`` behaves against conforming and non-conforming duck objects.
The set of declared members per protocol is the public structural contract,
so it is exercised through the only mechanism callers actually rely on --
structural ``isinstance`` narrowing -- never through private attributes.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Protocol, get_protocol_members, is_protocol, runtime_checkable

import flext_infra

import tests
from tests import p

# The protocols under test; each one's members are read from the protocol
# itself (typing.get_protocol_members), never copied into the test.
_PROTOCOL_NAMES: tuple[str, ...] = (
    "Server",
    "Client",
    "Streaming",
    "Service",
    "Channel",
    "Metrics",
    "Configuration",
)
_PROTOCOL_CONTRACTS: Mapping[str, tuple[str, ...]] = {
    name: tuple(sorted(get_protocol_members(getattr(p.Grpc, name))))
    for name in _PROTOCOL_NAMES
}


def _build_conforming_instance(
    members: tuple[str, ...],
) -> p.Tests.DuckInstance:
    """Create a duck-typed instance exposing exactly ``members`` as callables.

    Returns:
        The resulting ``p.Tests.DuckInstance``.

    """
    namespace = {name: (lambda: None) for name in members}
    instance: p.Tests.DuckInstance = type("Conforming", (), namespace)()
    return instance


def _build_partial_instance(
    members: tuple[str, ...],
    *,
    omit: str,
) -> p.Tests.DuckInstance:
    """Create a duck-typed instance exposing every member except ``omit``.

    Returns:
        The resulting ``p.Tests.DuckInstance``.

    """
    namespace = {name: (lambda: None) for name in members if name != omit}
    instance: p.Tests.DuckInstance = type("Partial", (), namespace)()
    return instance


class TestsFlextGrpcProtocolsUnit:
    """Behavioral contract tests for the ``p.Grpc.*`` protocols."""

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "protocol_name", _PROTOCOL_NAMES
    )
    def test_grpc_protocol_is_a_protocol(protocol_name: str) -> None:
        """Each Grpc member is reported as a typing Protocol."""
        protocol = getattr(p.Grpc, protocol_name)

        tests.tm.ok(is_protocol(protocol))

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "protocol_name", _PROTOCOL_NAMES
    )
    def test_conforming_object_satisfies_protocol(protocol_name: str) -> None:
        """An object exposing all required members passes isinstance."""
        members = _PROTOCOL_CONTRACTS[protocol_name]
        protocol = getattr(p.Grpc, protocol_name)

        instance = _build_conforming_instance(members)

        tests.tm.ok(isinstance(instance, protocol))

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("protocol_name", "missing_member"),
        [
            (name, member)
            for name, members in _PROTOCOL_CONTRACTS.items()
            for member in members
        ],
    )
    def test_object_missing_one_member_fails_protocol(
        protocol_name: str,
        missing_member: str,
    ) -> None:
        """Omitting any single required member fails isinstance narrowing."""
        members = _PROTOCOL_CONTRACTS[protocol_name]
        protocol = getattr(p.Grpc, protocol_name)

        instance = _build_partial_instance(members, omit=missing_member)

        tests.tm.fail(isinstance(instance, protocol))

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "protocol_name", _PROTOCOL_NAMES
    )
    def test_unrelated_object_fails_protocol(protocol_name: str) -> None:
        """A plain object with none of the members fails isinstance."""
        protocol = getattr(p.Grpc, protocol_name)

        tests.tm.fail(isinstance(object(), protocol))

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "protocol_name", _PROTOCOL_NAMES
    )
    def test_protocol_is_runtime_checkable(protocol_name: str) -> None:
        """The protocol supports isinstance without raising (runtime_checkable)."""
        protocol = getattr(p.Grpc, protocol_name)

        # A non-runtime-checkable Protocol raises TypeError here; a
        # runtime-checkable one returns a bool. Reaching the assert proves
        # the observable runtime-checkability contract.
        result = isinstance(object(), protocol)

        tests.tm.fail(result)

    @staticmethod
    def test_tests_namespace_composes_source_protocols_observably() -> None:
        """A source-conforming duck object narrows through both namespaces.

        The tests namespace composes the source Grpc protocols, so the
        runtime-checkable protocol resolved through either namespace accepts
        the same object — the observable form of that composition.
        """
        instance = _build_conforming_instance(_PROTOCOL_CONTRACTS["Server"])

        tests.tm.ok(isinstance(instance, tests.FlextGrpcProtocols.Grpc.Server))
        tests.tm.ok(isinstance(instance, p.Grpc.Server))

    @staticmethod
    def test_conforming_object_can_type_narrow_via_protocol() -> None:
        """A user-defined class declared against the protocol is recognized."""

        @runtime_checkable
        class _Marker(Protocol):
            def start(self) -> None: ...

        # Sanity guard that our conforming builder yields real callables the
        # protocol machinery accepts, independent of the source definitions.
        instance = _build_conforming_instance(_PROTOCOL_CONTRACTS["Server"])

        tests.tm.ok(isinstance(instance, _Marker))
