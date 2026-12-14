"""Behavioral tests for flext_grpc.models public contract.

Asserts observable behavior only: field defaults, validators, computed
fields, immutability, and the r[T] outcomes of model methods and state
transitions. No private attribute access, no internal spying.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import flext_infra

import tests
from tests import c


class TestsFlextGrpcModelsUnit:
    """Behavioral contract tests for FlextGrpcModels.Grpc models."""

    # ------------------------------------------------------------------
    # Value message models: field contract, defaults, immutability
    # ------------------------------------------------------------------

    @staticmethod
    def test_echo_request_exposes_message() -> None:
        """EchoRequest carries the provided message on its public field."""
        request = tests.m.Grpc.EchoRequest(message="ping")

        tests.tm.that(request.message, eq="ping")

    @staticmethod
    def test_echo_response_defaults_server_id_and_message() -> None:
        """EchoResponse defaults server_id to empty and keeps the message."""
        response = tests.m.Grpc.EchoResponse(message="pong")

        tests.tm.that(response.message, eq="pong")
        tests.tm.that(response.server_id, eq="")

    @staticmethod
    def test_health_response_defaults_message_empty() -> None:
        """HealthResponse requires status and defaults message to empty."""
        response = tests.m.Grpc.HealthResponse(status="SERVING")

        tests.tm.that(response.status, eq="SERVING")
        tests.tm.that(response.message, eq="")

    @staticmethod
    def test_value_model_is_immutable() -> None:
        """Value models are frozen: assigning a field raises ValidationError."""
        request = tests.m.Grpc.EchoRequest(message="x")

        tests.tm.rejects_assignment(
            request, "message", "y", expected=tests.m.ValidationError
        )

    # ------------------------------------------------------------------
    # StreamInfo: validation via model_validate and numeric constraints
    # ------------------------------------------------------------------

    @staticmethod
    def test_stream_info_model_validate_populates_fields() -> None:
        """StreamInfo.model_validate maps the input payload onto public fields."""
        info = tests.m.Grpc.StreamInfo.model_validate({
            "stream_id": "s1",
            "stream_type": "unary",
            "target": "localhost:50051",
        })

        tests.tm.that(info.stream_id, eq="s1")
        tests.tm.that(info.stream_type, eq="unary")
        tests.tm.that(info.target, eq="localhost:50051")

    @staticmethod
    def test_stream_info_defaults_counters_to_zero() -> None:
        """StreamInfo defaults its counters and latency to zero."""
        info = tests.m.Grpc.StreamInfo(stream_id="s", stream_type="unary", target="t")

        tests.tm.that(info.total_requests_sent, eq=0)
        tests.tm.that(info.error_count, eq=0)
        tests.tm.that(info.average_latency_ms, eq=0.0)

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "field", ["total_requests_sent", "error_count"]
    )
    def test_stream_info_rejects_negative_counters(field: str) -> None:
        """Non-negative counter constraints reject negative values."""
        with flext_infra.FlextInfraTestRunner.nodes.raises(tests.m.ValidationError):
            tests.m.Grpc.StreamInfo.model_validate({
                "stream_id": "s",
                "stream_type": "unary",
                "target": "t",
                field: -1,
            })

    # ------------------------------------------------------------------
    # Config models: default contract
    # ------------------------------------------------------------------

    @staticmethod
    def test_client_config_uses_provided_target_and_timeout() -> None:
        """ClientConfig stores the target and timeout it is given."""
        config = tests.m.Grpc.ClientConfig(target="127.0.0.1:50051", timeout=30.0)

        tests.tm.that(config.target, eq="127.0.0.1:50051")
        tests.tm.that(config.timeout, eq=30.0)

    @staticmethod
    def test_client_config_applies_defaults() -> None:
        """ClientConfig exposes a concrete default target endpoint."""
        config = tests.m.Grpc.ClientConfig()

        tests.tm.that(config.target, eq="127.0.0.1:50051")

    @staticmethod
    def test_channel_config_defaults_options_to_none() -> None:
        """ChannelConfig keeps the address and defaults options to None."""
        config = tests.m.Grpc.ChannelConfig(address="localhost:50051")

        tests.tm.that(config.address, eq="localhost:50051")
        tests.tm.that(config.options, eq=None)

    # ------------------------------------------------------------------
    # OperationSpec / Request / Response: validators and computed fields
    # ------------------------------------------------------------------

    @staticmethod
    def test_operation_spec_rejects_blank_name() -> None:
        """OperationSpec strips and rejects whitespace-only names."""
        with flext_infra.FlextInfraTestRunner.nodes.raises(tests.m.ValidationError):
            tests.m.Grpc.OperationSpec(name="   ", entity_type="server")

    @staticmethod
    def test_request_valid_true_for_named_operation() -> None:
        """Request.valid computed field is True when the operation is named."""
        request = tests.m.Grpc.Request(
            operation=tests.m.Grpc.OperationSpec(name="op", entity_type="server"),
        )

        tests.tm.ok(request.valid)

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("success", "error", "expected"),
        [
            (True, None, False),
            (False, None, True),
            (True, "boom", True),
            (False, "boom", True),
        ],
    )
    def test_response_has_error_reflects_success_and_error(
        *,
        success: bool,
        error: str | None,
        expected: bool,
    ) -> None:
        """Response.has_error is True on failure or whenever an error is set."""
        response = tests.m.Grpc.Response(success=success, error=error)

        tests.tm.that(response.has_error, eq=expected)

    # ------------------------------------------------------------------
    # Payload: value normalization contract
    # ------------------------------------------------------------------

    @staticmethod
    def test_payload_from_values_normalizes_none_and_complex() -> None:
        """from_values maps None to "" and stringifies non-primitive values."""
        payload = tests.m.Grpc.Payload.from_values(missing=None, count=1, items=[1, 2])

        values = dict(payload.values)
        tests.tm.that(values["missing"], eq="")
        tests.tm.that(values[c.Aggregation.COUNT], eq=1)
        tests.tm.that(values["items"], eq="[1, 2]")

    # ------------------------------------------------------------------
    # StateMachine: transition returns r[T] with correct outcome
    # ------------------------------------------------------------------

    @staticmethod
    def test_state_machine_allows_permitted_transition() -> None:
        """A permitted transition succeeds and reports the target state."""
        machine = tests.m.Grpc.StateMachine()

        result = machine.transition("idle", "ready", {"idle": {"ready"}})

        tests.tm.ok(result.success)
        tests.tm.that(result.unwrap().state, eq="ready")

    @staticmethod
    def test_state_machine_rejects_disallowed_transition() -> None:
        """A disallowed transition fails with a descriptive error."""
        machine = tests.m.Grpc.StateMachine()

        result = machine.transition("idle", "running", {"idle": {"ready"}})

        tests.tm.fail(result.success)
        tests.tm.that(result.error, none=False)
        tests.tm.that(result.error, has="running")

    # ------------------------------------------------------------------
    # Channel: lifecycle transitions and business-rule validation
    # ------------------------------------------------------------------


class TestsFlextGrpcModelsEntities:
    """Behavioral contract tests for channel, server, service and stream entities."""

    @staticmethod
    def test_channel_connect_advances_to_connecting() -> None:
        """connect() from idle succeeds and yields a connecting channel."""
        channel = tests.m.Grpc.Channel(target="localhost:50051")

        result = channel.connect()

        tests.tm.ok(result.success)
        tests.tm.that(result.unwrap().state, eq="connecting")

    @staticmethod
    def test_channel_mark_ready_requires_connecting_first() -> None:
        """mark_ready() fails from idle but succeeds after connect()."""
        channel = tests.m.Grpc.Channel(target="localhost:50051")

        tests.tm.fail(channel.mark_ready().success)

        connecting = channel.connect().unwrap()
        ready = connecting.mark_ready()
        tests.tm.ok(ready.success)
        tests.tm.ok(ready.unwrap().ready())

    @staticmethod
    def test_channel_rejects_empty_target_business_rule() -> None:
        """validate_business_rules fails for a blank channel target."""
        channel = tests.m.Grpc.Channel(target="   ")

        result = channel.validate_business_rules()

        tests.tm.fail(result.success)

    @staticmethod
    def test_channel_accepts_valid_target_business_rule() -> None:
        """validate_business_rules succeeds for a non-empty target."""
        channel = tests.m.Grpc.Channel(target="localhost:50051")

        tests.tm.ok(channel.validate_business_rules().success)

    # ------------------------------------------------------------------
    # Server: lifecycle transitions and validation
    # ------------------------------------------------------------------

    @staticmethod
    def test_server_start_transitions_to_starting() -> None:
        """start() from stopped succeeds and yields a starting server."""
        server = tests.m.Grpc.Server(host="localhost", port=50051)

        result = server.start()

        tests.tm.ok(result.success)
        tests.tm.that(result.unwrap().state, eq="starting")

    @staticmethod
    def test_server_mark_stopped_fails_when_not_running() -> None:
        """mark_stopped() is rejected from a stopped state."""
        server = tests.m.Grpc.Server(host="localhost", port=50051)

        tests.tm.fail(server.mark_stopped().success)

    @staticmethod
    def test_server_rejects_blank_host_business_rule() -> None:
        """validate_business_rules fails when the bind host is blank."""
        server = tests.m.Grpc.Server(host="   ", port=50051)

        tests.tm.fail(server.validate_business_rules().success)

    @staticmethod
    def test_server_accepts_valid_configuration() -> None:
        """validate_business_rules succeeds for a well-formed server."""
        server = tests.m.Grpc.Server(host="localhost", port=50051)

        tests.tm.ok(server.validate_business_rules().success)

    # ------------------------------------------------------------------
    # Service: field validators and functional method management
    # ------------------------------------------------------------------

    @staticmethod
    def test_service_rejects_empty_name() -> None:
        """Service name validator rejects a blank name."""
        with flext_infra.FlextInfraTestRunner.nodes.raises(tests.m.ValidationError):
            tests.m.Grpc.Service(name="", methods=("a",))

    @staticmethod
    def test_service_rejects_empty_methods() -> None:
        """Service methods validator rejects an empty method tuple."""
        with flext_infra.FlextInfraTestRunner.nodes.raises(tests.m.ValidationError):
            tests.m.Grpc.Service(name="svc", methods=())

    @staticmethod
    def test_service_add_method_appends_new_and_rejects_duplicate() -> None:
        """add_method appends a new method and refuses duplicates."""
        service = tests.m.Grpc.Service(name="svc", methods=("a",))

        added = service.add_method("b")
        tests.tm.ok(added.success)
        tests.tm.that(added.unwrap().methods, has="b")

        tests.tm.fail(service.add_method("a").success)

    @staticmethod
    def test_service_has_method_reflects_membership() -> None:
        """has_method reports whether a method name is registered."""
        service = tests.m.Grpc.Service(name="svc", methods=("a",))

        tests.tm.ok(service.has_method("a"))
        tests.tm.fail(service.has_method("z"))

    # ------------------------------------------------------------------
    # Client / GrpcStream: connect delegation and validators
    # ------------------------------------------------------------------

    @staticmethod
    def test_client_connect_to_creates_channel_for_target() -> None:
        """connect_to attaches a channel bound to the requested target."""
        result = tests.m.Grpc.Client().connect_to("localhost:50051")

        tests.tm.ok(result.success)
        client = result.unwrap()
        channel = tests.tm.not_none(client.channel)
        tests.tm.that(channel.target, eq="localhost:50051")

    @staticmethod
    def test_grpc_stream_rejects_blank_method_name() -> None:
        """GrpcStream method_name validator rejects whitespace-only names."""
        with flext_infra.FlextInfraTestRunner.nodes.raises(tests.m.ValidationError):
            tests.m.Grpc.GrpcStream(method_name="   ")
