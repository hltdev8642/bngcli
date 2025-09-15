"""bngcli - BeamNG Lua console utility.

Provides a CLI to send Lua commands to a running BeamNG.drive instance using
(optionally) beamngpy or by spawning/interacting with the native console tool.
This package is in early development.
"""
from importlib.metadata import version, PackageNotFoundError

__all__ = ["__version__"]

try:
    __version__ = version("bngcli")
except PackageNotFoundError:  # pragma: no cover - during local dev without install
    __version__ = "0.0.0"
