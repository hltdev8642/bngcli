# bngcli

BeamNG Lua console utility (early dev). Provides a command-line interface to send Lua code to a running BeamNG.drive instance.

## Features (current)
- Send single Lua snippet: `bngcli send "return 1+1"`
- Interactive REPL: `bngcli repl`
- Version display
- Config discovery via config file / env vars / CLI flags
- Structured logging with `--verbose` flag
- PowerShell completion support
- Rich error handling and tracebacks
- **Console integration**: Automatic fallback to BeamNG's console.x64.exe when networking unavailable

## Planned / Roadmap
- BeamNG native console process integration (console.x64.exe)
- WebUI websocket transport option (see below)
- Vehicle context execution helpers
- Multi-line REPL with history and syntax highlight
- Script execution from file
- Lua syntax validation
- Connection health monitoring

## Future: WebUI WebSocket Integration

### Architecture Overview
The WebUI approach would complement the existing beamngpy socket method by providing an alternative transport layer:

```
┌─────────────────┐    WebSocket    ┌─────────────────┐
│   bngcli CLI    │◄──────────────►│ BeamNG WebUI    │
│                 │                │   (localhost)   │
└─────────────────┘                └─────────────────┘
        │                                   │
        │ HTTP/WS                           │
        ▼                                   ▼
┌─────────────────┐    Lua Engine    ┌─────────────────┐
│   Lua Console   │◄──────────────►│   BeamNG Core    │
│   Interface     │                │                 │
└─────────────────┘                └─────────────────┘
```

### Implementation Strategy
1. **WebSocket Connection**: Connect to BeamNG's WebUI WebSocket endpoint (typically `ws://localhost:8080`)
2. **Message Protocol**: Use BeamNG's WebUI message format for Lua execution
3. **Fallback Logic**: Automatically detect and prefer beamngpy when available, fall back to WebUI
4. **Security**: Validate WebSocket origin and implement connection timeouts

### Benefits
- No dependency on beamngpy installation
- Works with any BeamNG version that has WebUI enabled
- Potentially more stable connection handling
- Could support additional WebUI features (vehicle data, UI manipulation)

### Current Status
- Placeholder connection logic exists in `connection.py`
- WebUI research needed to determine exact WebSocket endpoints and message formats
- Would require BeamNG WebUI to be enabled in game settings

## Install (development)

```bash
pip install -e .[beamng,dev]
```

(beamng extra optional if you want beamngpy support.)

## Usage

The CLI automatically detects available connection methods and uses the best option:

1. **Primary**: beamngpy (if installed and BeamNG networking enabled)
2. **Fallback**: BeamNG console.x64.exe (works with any BeamNG version)

### CLI Commands

Send a Lua command:

```bash
bngcli send "print('Hello from CLI!'); return 1 + 1"
# Output: Hello from CLI!
#         Result: 2
```

Start interactive REPL:

```bash
bngcli repl
# Then type Lua commands interactively
# lua> print("Hello!")
# → Hello!
# lua> exit
```

Show version:

```bash
bngcli version
```

Enable verbose logging:

```bash
bngcli --verbose send "print('Debug mode!')"
```

## PowerShell Completion

Install tab completion for PowerShell:

```bash
bngcli completion powershell --install
```

Or generate completion script manually:

```bash
bngcli completion powershell
```

## Configuration Precedence

1. CLI flags
2. Environment vars (BNGCLI_HOST, BNGCLI_PORT, BNGCLI_TIMEOUT, BNGCLI_BEAMNG_HOME)
3. Config file (`$BNGCLI_CONFIG`, `~/.config/bngcli/config.toml`, `~/.bngcli.toml`)
4. Defaults

## Example Config File

```toml
host = "127.0.0.1"
port = 64256
timeout = 5.0
beamng_home = "C:/Program Files (x86)/Steam/steamapps/common/BeamNG.drive"
```

## Errors

Connection errors exit with code 1; execution errors exit with code 2.

### Troubleshooting

#### "Cannot send, not connected to the simulator"

- Ensure BeamNG.drive is running with `-tcom -console` flags
- **Make sure "Experimental Networking" is ENABLED in BeamNG Settings > Gameplay > Experimental** (if available)
- Wait for BeamNG to fully load the main menu before running CLI commands
- Check that no firewall is blocking the connection on port 64256
- Verify port 64256 is listening: `netstat -ano | findstr :64256`

#### "Experimental Networking option not available"

- ✅ **SOLVED**: The CLI now automatically falls back to BeamNG's console.x64.exe
- No additional setup required - just run `bngcli send "your lua code"`
- The console integration works with any BeamNG version

#### "Failed to initialize application"

- This occurs when beamngpy tries to start BeamNG but an instance is already running
- The CLI now automatically connects to existing instances (no fix needed)

#### "beamngpy not installed"

- Install with: `pip install -e .[beamng]`
- Or use console-only mode (no beamngpy required)

#### Console execution errors

- Some BeamNG APIs may not be available when running console without full game environment
- This is expected - the console provides access to core Lua functionality

## Logging

Use `--verbose` or `-v` for debug-level logging including connection details and full tracebacks.

## License

MIT
