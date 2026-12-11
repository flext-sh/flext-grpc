# AUTO-GENERATED FILE — Regenerate with: make check
"""Flext Grpc. Constants package.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from flext_core.lazy import install_lazy_exports

if TYPE_CHECKING:
    from flext_grpc._constants.base import FlextGrpcConstantsBase
    from flext_grpc._constants.derived import FlextGrpcConstantsDerived


_LAZY_IMPORTS: dict[str, str | tuple[str, str]] = {
    "FlextGrpcConstantsBase": ".base",
    "FlextGrpcConstantsDerived": ".derived",
}
__all__ = ("FlextGrpcConstantsBase", "FlextGrpcConstantsDerived")

install_lazy_exports(__name__, globals(), _LAZY_IMPORTS)
