from __future__ import annotations

import os
import pathlib
try:  # Python 3.11+ has tomllib in stdlib
    import tomllib as tomli  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    import tomli  # type: ignore
from dataclasses import dataclass
from typing import Optional

CONFIG_LOCATIONS = [
    pathlib.Path(os.getenv("BNGCLI_CONFIG", "")),
    pathlib.Path.home() / ".config" / "bngcli" / "config.toml",
    pathlib.Path.home() / ".bngcli.toml",
]

DEFAULTS = {
    "beamng_home": None,
    "host": "127.0.0.1",
    "port": 64256,  # placeholder; may differ for beamngpy vs console
    "timeout": 5.0,
}

@dataclass
class Settings:
    beamng_home: Optional[str]
    host: str
    port: int
    timeout: float

    @classmethod
    def load(cls, env: dict | None = None) -> "Settings":
        env = env or os.environ
        data = DEFAULTS.copy()

        # Config files precedence (first existing wins)
        for path in CONFIG_LOCATIONS:
            if not path:
                continue
            try:
                if path.is_file():
                    with path.open("rb") as f:
                        file_data = tomli.load(f)
                    data.update({k: v for k, v in file_data.items() if v is not None})
                    break
            except Exception:
                # Silently ignore malformed config
                pass

        # Environment variables override
        if env.get("BNGCLI_BEAMNG_HOME"):
            data["beamng_home"] = env["BNGCLI_BEAMNG_HOME"]
        if env.get("BNGCLI_HOST"):
            data["host"] = env["BNGCLI_HOST"]
        if env.get("BNGCLI_PORT"):
            try:
                data["port"] = int(env["BNGCLI_PORT"])
            except ValueError:
                pass
        if env.get("BNGCLI_TIMEOUT"):
            try:
                data["timeout"] = float(env["BNGCLI_TIMEOUT"])
            except ValueError:
                pass

        # Auto-detect BeamNG home on Windows if not specified
        if data["beamng_home"] is None and os.name == "nt":
            possible = [
                pathlib.Path(os.getenv("PROGRAMFILES", "")) / "Steam" / "steamapps" / "common" / "BeamNG.drive",
                pathlib.Path(os.getenv("PROGRAMFILES(X86)", "")) / "Steam" / "steamapps" / "common" / "BeamNG.drive",
            ]
            for p in possible:
                if p.exists():
                    data["beamng_home"] = str(p)
                    break

        return cls(
            beamng_home=data["beamng_home"],
            host=data["host"],
            port=int(data["port"]),
            timeout=float(data["timeout"]),
        )
