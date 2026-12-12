# AUTO-GENERATED FILE — Regenerate with: make check
"""Flext Grpc. Typings package.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from flext_core.lazy import install_lazy_exports

if TYPE_CHECKING:
    from flext_grpc._typings.base import FlextGrpcTypingsBase
    from flext_grpc._typings.domain import FlextGrpcTypesDomain


_LAZY_IMPORTS: dict[str, str | tuple[str, str]] = {
    "FlextGrpcTypesDomain": ".domain",
    "FlextGrpcTypingsBase": ".base",
}
__all__ = ("FlextGrpcTypesDomain", "FlextGrpcTypingsBase")

install_lazy_exports(__name__, globals(), _LAZY_IMPORTS)
