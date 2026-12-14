"""Behavioral unit tests for the gRPC error hierarchy.

Exercises the public contract of ``FlextGrpcErrors``: raisability, message
propagation via ``str(error)``, the public ``field`` / ``config_key`` state,
and the semantic inheritance each specialized error promises (validation,
connection, timeout, configuration).

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import flext_infra

import tests
from flext_grpc import FlextGrpcErrors
from tests import e


class TestsFlextGrpcErrors:
    """Behavioral contract for the FlextGrpcErrors exception family."""

    @staticmethod
    def test_base_error_carries_message_and_raises() -> None:
        """Error propagates its message and is catchable as the core base.

        Raises:
            Error: If Base gRPC error occurred.

        """
        message = "Base gRPC error occurred"
        with flext_infra.FlextInfraTestRunner.nodes.raises(e.BaseError) as caught:
            raise FlextGrpcErrors.Error(message)
        tests.tm.that(str(caught.value), has=message)

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("factory", "message"),
        [
            (FlextGrpcErrors.Error, "base failure"),
            (FlextGrpcErrors.ValidationError, "invalid request"),
            (FlextGrpcErrors.GrpcConnectionError, "channel down"),
            (FlextGrpcErrors.GrpcTimeoutError, "deadline exceeded"),
            (FlextGrpcErrors.ConfigurationError, "bad settings"),
        ],
    )
    def test_every_error_raises_as_base_and_reports_message(
        factory: type[Exception],
        message: str,
    ) -> None:
        """Each error is raisable, an Exception, and echoes its message."""
        with flext_infra.FlextInfraTestRunner.nodes.raises(e.BaseError) as caught:
            raise factory(message)
        tests.tm.that(caught.value, is_=Exception)
        tests.tm.that(str(caught.value), has=message)

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("factory", "semantic_parent"),
        [
            (FlextGrpcErrors.ValidationError, e.ValidationError),
            (FlextGrpcErrors.GrpcConnectionError, e.FlextConnectionError),
            (FlextGrpcErrors.GrpcTimeoutError, e.FlextTimeoutError),
            (FlextGrpcErrors.ConfigurationError, e.ConfigurationError),
        ],
    )
    def test_specialized_error_keeps_its_semantic_category(
        factory: type[Exception],
        semantic_parent: type[Exception],
    ) -> None:
        """A specialized error is-a its core semantic category, not a sibling."""
        error = factory("boom")
        tests.tm.that(error, is_=semantic_parent)

    @staticmethod
    def test_connection_error_is_not_a_validation_error() -> None:
        """Distinct categories do not collapse: a connection error is not validation.

        Raises:
            GrpcConnectionError: If channel down.

        """
        message = "channel down"
        with flext_infra.FlextInfraTestRunner.nodes.raises(
            e.FlextConnectionError
        ) as caught:
            raise FlextGrpcErrors.GrpcConnectionError(message)

        def not_validation_error(value: object) -> bool:
            return not isinstance(value, e.ValidationError)

        tests.tm.that(
            caught.value,
            where=not_validation_error,
        )

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "field", ["username", "データ", None]
    )
    def test_validation_error_exposes_field_state(field: str | None) -> None:
        """ValidationError publishes the field it was constructed with."""
        error = FlextGrpcErrors.ValidationError("Invalid field value", field=field)
        tests.tm.that(str(error), has="Invalid field value")
        if field is None:
            tests.tm.that(error.field, none=True)
        else:
            tests.tm.that(error.field, eq=field)

    @staticmethod
    def test_validation_error_field_defaults_to_none() -> None:
        """ValidationError omitting field reports None, not a fabricated value."""
        error = FlextGrpcErrors.ValidationError("General validation error")
        tests.tm.that(error.field, none=True)

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "config_key", ["port", "complex_setting", None]
    )
    def test_configuration_error_exposes_config_key_state(
        config_key: str | None,
    ) -> None:
        """ConfigurationError publishes the config_key it was constructed with."""
        error = FlextGrpcErrors.ConfigurationError(
            "Invalid configuration",
            config_key=config_key,
        )
        tests.tm.that(str(error), has="Invalid configuration")
        if config_key is None:
            tests.tm.that(error.config_key, none=True)
        else:
            tests.tm.that(error.config_key, eq=config_key)

    @staticmethod
    def test_configuration_error_config_key_defaults_to_none() -> None:
        """ConfigurationError omitting config_key reports None."""
        error = FlextGrpcErrors.ConfigurationError("Configuration error")
        tests.tm.that(error.config_key, none=True)
