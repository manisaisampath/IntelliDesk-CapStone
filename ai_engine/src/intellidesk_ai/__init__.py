"""Importable foundation package for the IntelliDesk AI engine."""

from .config import AISettings
from .errors import AIError, ErrorCategory

PACKAGE_NAME = "IntelliDesk AI Engine"
__version__ = "0.1.0"

__all__ = [
    "AISettings",
    "AIError",
    "ErrorCategory",
    "PACKAGE_NAME",
    "__version__",
]
