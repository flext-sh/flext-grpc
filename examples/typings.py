"""FLEXT gRPC example type aliases.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import flext_grpc
from flext_grpc import FlextGrpcTypes


class ExamplesFlextGrpcTypes(FlextGrpcTypes):
    """Example type aliases for flext-grpc."""

    class Grpc(FlextGrpcTypes.Grpc):
        """gRPC example type namespace."""

        type CompleteSetup = flext_grpc.FlextGrpcModels.Grpc.CompleteSetup


t = ExamplesFlextGrpcTypes

__all__: list[str] = ["ExamplesFlextGrpcTypes", "t"]
