from __future__ import annotations

import subprocess
import sys
import shutil
import tempfile
import pathlib
from dataclasses import dataclass
from typing import Optional

try:
    import beamngpy  # type: ignore
except ImportError:  # pragma: no cover
    beamngpy = None  # type: ignore


class BeamNGConnectionError(RuntimeError):
    pass


@dataclass
class CommandResult:
    ok: bool
    output: str
    error: Optional[str] = None


class Connection:
    """Abstract connection to BeamNG.

    Strategy:
    1. If beamngpy is installed, try to open a remote Lua socket and send code.
    2. Otherwise, use console.x64.exe to execute Lua files directly.
    """

    def __init__(self, host: str = "127.0.0.1", port: int = 64256, timeout: float = 5.0, beamng_home: Optional[str] = None):
        self.host = host
        self.port = port
        self.timeout = timeout
        self.beamng_home = beamng_home
        self._bng = None
        self._console_path = None

    def connect(self):  # pragma: no cover - interactive
        if beamngpy:
            try:
                # Pass beamng_home if provided
                kwargs = {'host': self.host, 'port': self.port}
                if self.beamng_home:
                    kwargs['home'] = self.beamng_home
                self._bng = beamngpy.BeamNGpy(**kwargs)
                # Connect to existing BeamNG instance instead of launching new one
                self._bng.open(launch=False)
                
                # Test the connection by sending a simple command
                try:
                    self._bng.queue_lua_command("return true", response=False)
                    return  # Connection successful
                except Exception:
                    # Connection test failed, clean up
                    try:
                        self._bng.close()
                    except Exception:
                        pass
                    self._bng = None
                    # Fall through to console fallback
                    
            except Exception as e:  # noqa: BLE001
                # If beamngpy fails, try console fallback
                self._bng = None
        
        # Try console fallback
        self._console_path = self._find_console()
        if self._console_path:
            return
        
        raise BeamNGConnectionError("Neither beamngpy connection nor console.x64.exe found")

    def _find_console(self) -> Optional[str]:
        """Find console.x64.exe path."""
        # Try beamng_home first
        if self.beamng_home:
            candidate = pathlib.Path(self.beamng_home) / "Bin64" / "console.x64.exe"
            if candidate.exists():
                return str(candidate)
        
        # Try common BeamNG installation paths
        common_paths = [
            "H:\\SteamLibrary\\steamapps\\common\\BeamNG.drive\\Bin64\\console.x64.exe",
            "C:\\Program Files\\BeamNG.drive\\Bin64\\console.x64.exe",
            "C:\\Program Files (x86)\\BeamNG.drive\\Bin64\\console.x64.exe",
        ]
        
        for path in common_paths:
            if pathlib.Path(path).exists():
                return path
        
        # Try PATH
        return shutil.which("console.x64.exe")

    def close(self):  # pragma: no cover - interactive
        if self._bng:
            try:
                self._bng.close()
            finally:
                self._bng = None

    def send_lua(self, code: str, context: str = "core") -> CommandResult:
        """Send a Lua snippet.

        context could be 'core' or 'vehicle'; mapping depends on beamngpy API.
        """
        if self._bng:
            try:
                # Use the correct beamngpy method: queue_lua_command
                result = self._bng.queue_lua_command(code, response=True)
                return CommandResult(True, str(result))
            except Exception as e:  # noqa: BLE001
                return CommandResult(False, "", error=str(e))
        
        # Use console fallback
        if self._console_path:
            return self._execute_via_console(code)
        
        return CommandResult(False, "", error="No active connection")

    def _execute_via_console(self, code: str) -> CommandResult:
        """Execute Lua code via console.x64.exe."""
        try:
            # Create a temporary Lua file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.lua', delete=False) as f:
                # Add print statements to capture output
                lua_code = f"""
-- Capture print output
local original_print = print
local output_buffer = {{}}

print = function(...)
    local args = {{...}}
    for i, arg in ipairs(args) do
        table.insert(output_buffer, tostring(arg))
    end
    original_print(...)
end

-- Execute the user's code
do
{code}
end

-- Return output buffer as JSON-like string
if #output_buffer > 0 then
    print("BNGCLI_OUTPUT:" .. table.concat(output_buffer, "|"))
end
"""
                f.write(lua_code)
                temp_file = f.name
            
            # Execute with console
            result = subprocess.run(
                [self._console_path, "file", temp_file],
                capture_output=True,
                text=True,
                timeout=self.timeout
            )
            
            # Clean up temp file
            pathlib.Path(temp_file).unlink(missing_ok=True)
            
            if result.returncode == 0:
                # Extract our custom output marker
                output_lines = result.stdout.split('\n')
                custom_output = []
                for line in output_lines:
                    if line.startswith("BNGCLI_OUTPUT:"):
                        custom_output.append(line[14:])  # Remove marker
                
                if custom_output:
                    return CommandResult(True, '\n'.join(custom_output))
                else:
                    return CommandResult(True, result.stdout.strip())
            else:
                return CommandResult(False, "", error=result.stderr.strip())
                
        except subprocess.TimeoutExpired:
            return CommandResult(False, "", error=f"Console execution timed out after {self.timeout}s")
        except Exception as e:  # noqa: BLE001
            return CommandResult(False, "", error=f"Console execution failed: {e}")


def find_console_executable(beamng_home: Optional[str] = None) -> Optional[str]:
    """Find console.x64.exe path for standalone console usage."""
    if beamng_home:
        candidate = pathlib.Path(beamng_home) / "Bin64" / "console.x64.exe"
        if candidate.exists():
            return str(candidate)
    
    # Try common BeamNG installation paths
    common_paths = [
        "H:\\SteamLibrary\\steamapps\\common\\BeamNG.drive\\Bin64\\console.x64.exe",
        "C:\\Program Files\\BeamNG.drive\\Bin64\\console.x64.exe",
        "C:\\Program Files (x86)\\BeamNG.drive\\Bin64\\console.x64.exe",
    ]
    
    for path in common_paths:
        if pathlib.Path(path).exists():
            return path
    
    # Try PATH
    return shutil.which("console.x64.exe")
