"""Behavioral tests for flext_grpc.entities (gRPC domain models).

Copyright (c) 2026 FLEXT Team. All rights reserved.
tests/unit/test_entities
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import flext_infra

import tests
from tests import c, p


@flext_infra.FlextInfraTestRunner.nodes.fixture
def channel() -> p.Grpc.Channel:
    """Idle channel bound to a concrete target.

    Returns:
        The resulting ``m.Grpc.Channel``.

    """
    return tests.m.Grpc.Channel(
        target="localhost:50051",
        state=c.Grpc.ChannelState.IDLE,
        options={},
        domain_events=[],
    )


@flext_infra.FlextInfraTestRunner.nodes.fixture
def server() -> p.Grpc.Server:
    """Return a stopped server with no registered services.

    Returns:
        The resulting ``m.Grpc.Server``.

    """
    return tests.m.Grpc.Server(
        host="localhost",
        port=50051,
        services=[],
        domain_events=[],
    )


class TestsFlextGrpcEntitiesServer:
    """Public-contract behavior of the gRPC server entity."""

    @staticmethod
    def test_server_exposes_constructor_field_state() -> None:
        """Server surfaces host, port and explicit max_workers as public state."""
        entity = tests.m.Grpc.Server(
            host="localhost",
            port=50051,
            max_workers=10,
            services=[],
            domain_events=[],
        )
        tests.tm.that(entity.host, eq="localhost")
        tests.tm.that(entity.port, eq=50051)
        tests.tm.that(entity.max_workers, eq=10)

    @staticmethod
    def test_server_defaults_max_workers_when_omitted() -> None:
        """Omitting max_workers yields the documented default of 10."""
        entity = tests.m.Grpc.Server(
            host="localhost",
            port=50051,
            services=[],
            domain_events=[],
        )
        tests.tm.that(entity.max_workers, eq=10)

    @staticmethod
    def test_server_lifecycle_transitions_through_running_and_stopped(
        server: p.Grpc.Server,
    ) -> None:
        """Start -> mark_running -> stop -> mark_stopped walks the full lifecycle."""
        starting = tests.tm.ok(server.start())
        tests.tm.that(starting.state, eq="starting")
        running = tests.tm.ok(starting.mark_running())
        tests.tm.that(running.state, eq="running")
        stopping = tests.tm.ok(running.stop())
        tests.tm.that(stopping.state, eq="stopping")
        tests.tm.that(tests.tm.ok(stopping.mark_stopped()).state, eq="stopped")

    @staticmethod
    def test_server_start_does_not_mutate_original(server: p.Grpc.Server) -> None:
        """Transitions return a new entity; the source stays stopped."""
        tests.tm.ok(server.start())
        tests.tm.that(server.state, eq="stopped")

    @staticmethod
    def test_server_mark_stopped_rejected_from_stopped(
        server: p.Grpc.Server,
    ) -> None:
        """mark_stopped from a stopped server fails with an explanatory error."""
        tests.tm.fail(server.mark_stopped(), has="Cannot mark stopped")

    @staticmethod
    def test_server_add_service_appends_to_public_services(
        server: p.Grpc.Server,
    ) -> None:
        """add_service returns a server whose services include the added entry."""
        service = object()
        updated = tests.tm.ok(server.add_service(service))
        updated_services = list(updated.services)
        tests.tm.that(len(updated_services), eq=1)

        def is_registered_service(value: object) -> bool:
            return value is service

        tests.tm.that(updated_services[0], where=is_registered_service)
        tests.tm.that(list(server.services), eq=[])

    @staticmethod
    def test_server_business_rules_reject_empty_host() -> None:
        """validate_business_rules fails for a server bound to an empty host."""
        entity = tests.m.Grpc.Server(host="", port=50051, services=[], domain_events=[])
        tests.tm.fail(entity.validate_business_rules(), has="host cannot be empty")

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("port", "max_workers"),
        [(70000, 10), (50051, 0)],
        ids=["out-of-range-port", "zero-workers"],
    )
    def test_server_construction_rejects_out_of_range_numeric_fields(
        port: int,
        max_workers: int,
    ) -> None:
        """Port and worker-count bounds are enforced at construction time."""
        with flext_infra.FlextInfraTestRunner.nodes.raises(tests.m.ValidationError):
            tests.m.Grpc.Server(
                host="localhost",
                port=port,
                max_workers=max_workers,
                services=[],
                domain_events=[],
            )

    @staticmethod
    def test_server_business_rules_pass_for_valid_config(
        server: p.Grpc.Server,
    ) -> None:
        """A well-formed server validates successfully."""
        tests.tm.ok(server.validate_business_rules())


class TestsFlextGrpcEntitiesChannel:
    """Public-contract behavior of the gRPC channel entity."""

    @staticmethod
    def test_channel_exposes_target(channel: p.Grpc.Channel) -> None:
        """Channel surfaces its configured target address."""
        tests.tm.that(channel.target, eq="localhost:50051")

    @staticmethod
    def test_channel_connect_transitions_idle_to_connecting(
        channel: p.Grpc.Channel,
    ) -> None:
        """Connect moves an idle channel to the connecting state."""
        tests.tm.that(tests.tm.ok(channel.connect()).state, eq="connecting")

    @staticmethod
    def test_channel_reaches_ready_then_returns_to_idle(
        channel: p.Grpc.Channel,
    ) -> None:
        """Connect -> mark_ready -> disconnect drives the readiness cycle."""
        ready = tests.tm.ok(tests.tm.ok(channel.connect()).mark_ready())
        tests.tm.that(ready.state, eq="ready")
        tests.tm.ok(ready.ready())
        tests.tm.that(tests.tm.ok(ready.disconnect()).state, eq="idle")

    @staticmethod
    def test_channel_mark_ready_rejected_from_idle(
        channel: p.Grpc.Channel,
    ) -> None:
        """mark_ready requires a connecting channel; idle input fails."""
        tests.tm.fail(channel.mark_ready())

    @staticmethod
    def test_channel_business_rules_pass_with_target(
        channel: p.Grpc.Channel,
    ) -> None:
        """A channel with a non-empty target validates successfully."""
        tests.tm.ok(channel.validate_business_rules())

    @staticmethod
    def test_channel_business_rules_fail_without_target() -> None:
        """An empty target fails validation with a descriptive error."""
        entity = tests.m.Grpc.Channel(target="", options={}, domain_events=[])
        tests.tm.fail(entity.validate_business_rules(), has="cannot be empty")

    @staticmethod
    def test_channel_copy_with_overrides_target(channel: p.Grpc.Channel) -> None:
        """copy_with returns a new channel carrying the overridden target."""
        tests.tm.that(
            tests.tm.ok(channel.copy_with(target="127.0.0.1:8080")).target,
            eq="127.0.0.1:8080",
        )


class TestsFlextGrpcEntitiesRelations:
    """Public-contract behavior of client, service and stream entities."""

    # ---- Client -----------------------------------------------------------

    @staticmethod
    def test_client_constructs_without_channel() -> None:
        """A client can be created without an attached channel."""
        tests.tm.that(
            tests.m.Grpc.Client(options={}, domain_events=[]).channel, none=True
        )

    @staticmethod
    def test_client_retains_attached_channel(channel: p.Grpc.Channel) -> None:
        """A channel passed at construction is exposed via the public field."""
        client = tests.m.Grpc.Client(
            channel=tests.m.Grpc.Channel.model_validate(channel, from_attributes=True),
            options={},
            domain_events=[],
        )
        tests.tm.that(client.channel, eq=channel)

    @staticmethod
    def test_client_connect_to_attaches_channel_for_target() -> None:
        """connect_to yields a client whose channel points at the requested target."""
        client = tests.m.Grpc.Client(options={}, domain_events=[])
        connected = tests.tm.ok(client.connect_to("localhost:50051"))
        attached = tests.tm.not_none(connected.channel)
        tests.tm.that(attached.target, eq="localhost:50051")

    @staticmethod
    def test_client_business_rules_pass_with_valid_channel(
        channel: p.Grpc.Channel,
    ) -> None:
        """A client holding a valid channel validates successfully."""
        client = tests.m.Grpc.Client(
            channel=tests.m.Grpc.Channel.model_validate(channel, from_attributes=True),
            options={},
            domain_events=[],
        )
        tests.tm.ok(client.validate_business_rules())

    @staticmethod
    def test_client_business_rules_fail_with_invalid_channel() -> None:
        """A client wrapping an invalid (empty-target) channel fails validation."""
        bad_channel = tests.m.Grpc.Channel(target="", options={}, domain_events=[])
        client = tests.m.Grpc.Client(channel=bad_channel, options={}, domain_events=[])
        tests.tm.fail(client.validate_business_rules(), has="Invalid channel")

    # ---- Service ----------------------------------------------------------

    @staticmethod
    def test_service_exposes_name_and_methods() -> None:
        """Service surfaces its name and registered methods."""
        service = tests.m.Grpc.Service(
            name="TestService",
            methods=["m1", "m2"],
            domain_events=[],
        )
        tests.tm.that(service.name, eq="TestService")
        tests.tm.that(list(service.methods), eq=["m1", "m2"])

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("name", "methods"),
        [("TestService", []), ("", ["m1"]), ("  ", ["m1"]), ("S", [" "])],
        ids=["empty-methods", "empty-name", "blank-name", "blank-method"],
    )
    def test_service_construction_rejects_invalid_name_or_methods(
        name: str,
        methods: list[str],
    ) -> None:
        """Service construction raises on empty/blank name or method entries."""
        with flext_infra.FlextInfraTestRunner.nodes.raises(tests.m.ValidationError):
            tests.m.Grpc.Service(name=name, methods=methods, domain_events=[])

    @staticmethod
    def test_service_add_method_appends_and_is_queryable() -> None:
        """add_method returns a service exposing the new method via has_method."""
        service = tests.m.Grpc.Service(name="S", methods=["m1"], domain_events=[])
        updated = tests.tm.ok(service.add_method("m2"))
        tests.tm.ok(updated.has_method("m2"))
        tests.tm.fail(service.has_method("m2"))

    @staticmethod
    def test_service_add_method_rejects_duplicate() -> None:
        """Adding an already-registered method fails rather than duplicating it."""
        service = tests.m.Grpc.Service(name="S", methods=["m1"], domain_events=[])
        tests.tm.fail(service.add_method("m1"), has="Invalid method")

    # ---- GrpcStream -------------------------------------------------------

    @staticmethod
    def test_stream_exposes_identity_and_type() -> None:
        """GrpcStream surfaces its identity, method name and stream type."""
        stream = tests.m.Grpc.GrpcStream(
            method_name="test_method",
            stream_type=c.Grpc.GrpcOperations.UNARY,
            domain_events=[],
        )
        tests.tm.that(stream.unique_id, is_=str)
        tests.tm.that(stream.unique_id.strip(), ne="")
        tests.tm.that(stream.method_name, eq="test_method")
        tests.tm.that(stream.stream_type, eq="unary")

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "method_name", ["", "   "], ids=["empty", "blank"]
    )
    def test_stream_construction_rejects_empty_method_name(
        method_name: str,
    ) -> None:
        """GrpcStream requires a non-empty method_name."""
        with flext_infra.FlextInfraTestRunner.nodes.raises(tests.m.ValidationError):
            tests.m.Grpc.GrpcStream(
                method_name=method_name,
                stream_type=c.Grpc.GrpcOperations.UNARY,
                domain_events=[],
            )
