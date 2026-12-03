"""Base protocols for flext-grpc.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from flext_cli import FlextCliProtocols


class FlextGrpcProtocolsBase:
    """Base protocols for flext-grpc."""

    @runtime_checkable
    class GrpcNamespace(FlextCliProtocols.BaseModel, Protocol):
        """Structural data contract projected from the owning model."""


__all__: list[str] = ["FlextGrpcProtocolsBase"]
