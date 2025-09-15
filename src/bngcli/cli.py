from __future__ import annotations

import logging
import pathlib
import subprocess
import sys
import typer
from rich.console import Console
from rich.logging import RichHandler
from rich.traceback import install as install_traceback
from .config import Settings
from .connection import Connection, BeamNGConnectionError
from . import __version__

app = typer.Typer(help="BeamNG Lua console utility.")
console = Console()
logger = logging.getLogger(__name__)


def setup_logging(verbose: bool = False):
    """Configure logging with rich handler."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(message)s",
        datefmt="[%X]",
        handlers=[RichHandler(console=console, rich_tracebacks=True, show_time=False)],
    )
    # Install rich traceback handler for unhandled exceptions
    install_traceback(show_locals=verbose, console=console)


def _load_settings(beamng_home: str | None, host: str, port: int, timeout: float) -> Settings:
    s = Settings.load()
    if beamng_home is not None:
        s.beamng_home = beamng_home
    if host is not None:
        s.host = host
    if port is not None:
        s.port = port
    if timeout is not None:
        s.timeout = timeout
    return s


@app.callback()
def main(
    ctx: typer.Context,
    beamng_home: str = typer.Option(None, help="BeamNG installation directory"),
    host: str = typer.Option(None, help="BeamNG host"),
    port: int = typer.Option(None, help="BeamNG port"),
    timeout: float = typer.Option(None, help="Connection timeout seconds"),
    verbose: bool = typer.Option(False, "-v", "--verbose", help="Verbose output"),
):
    ctx.ensure_object(dict)
    setup_logging(verbose)
    settings = _load_settings(beamng_home, host, port, timeout)
    ctx.obj["settings"] = settings
    ctx.obj["verbose"] = verbose
    logger.debug(f"Loaded settings: host={settings.host}, port={settings.port}, timeout={settings.timeout}")
    if settings.beamng_home:
        logger.debug(f"BeamNG home: {settings.beamng_home}")


@app.command()
def version():  # pragma: no cover - trivial
    """Show version."""
    console.print(f"bngcli version {__version__}")


@app.command()
def send(
    ctx: typer.Context,
    code: str = typer.Argument(..., help="Lua code snippet to execute, e.g. 'return 1+1'"),
    context: str = typer.Option("core", help="Execution context: core or vehicle"),
):
    settings: Settings = ctx.obj["settings"]
    logger.info(f"Sending Lua code to {settings.host}:{settings.port} (context: {context})")
    logger.debug(f"Code: {code}")
    
    conn = Connection(settings.host, settings.port, settings.timeout, settings.beamng_home)
    try:
        logger.debug("Connecting to BeamNG...")
        conn.connect()
        logger.debug("Connected successfully")
    except BeamNGConnectionError as e:
        logger.error(f"Connection failed: {e}")
        console.print(f"[red]Connection error:[/red] {e}")
        raise typer.Exit(1)
    except Exception as e:
        logger.exception(f"Unexpected connection error: {e}")
        console.print(f"[red]Unexpected error:[/red] {e}")
        raise typer.Exit(1)
    
    try:
        result = conn.send_lua(code, context=context)
        if result.ok:
            logger.info("Command executed successfully")
            console.print(f"[green]OK[/green]: {result.output}")
        else:
            logger.error(f"Command execution failed: {result.error}")
            console.print(f"[red]ERROR[/red]: {result.error}")
            raise typer.Exit(2)
    except Exception as e:
        logger.exception(f"Unexpected execution error: {e}")
        console.print(f"[red]Unexpected error:[/red] {e}")
        raise typer.Exit(1)
    finally:
        try:
            conn.close()
            logger.debug("Connection closed")
        except Exception as e:
            logger.warning(f"Error closing connection: {e}")


@app.command()
def repl(
    ctx: typer.Context,
    context: str = typer.Option("core", help="Execution context: core or vehicle"),
):
    """Start interactive Lua REPL."""
    settings: Settings = ctx.obj["settings"]
    console.print(f"[bold blue]BeamNG Lua REPL[/bold blue] - Connected to {settings.host}:{settings.port}")
    console.print("[dim]Type Lua commands or 'exit' to quit[/dim]")
    console.print()

    conn = Connection(settings.host, settings.port, settings.timeout, settings.beamng_home)
    try:
        logger.debug("Connecting to BeamNG for REPL...")
        conn.connect()
        console.print("[green]Connected to BeamNG![/green]")
        console.print()
    except BeamNGConnectionError as e:
        logger.error(f"Connection failed: {e}")
        console.print(f"[red]Connection error:[/red] {e}")
        raise typer.Exit(1)
    except Exception as e:
        logger.exception(f"Unexpected connection error: {e}")
        console.print(f"[red]Unexpected error:[/red] {e}")
        raise typer.Exit(1)

    try:
        while True:
            try:
                # Get user input
                code = console.input("[bold cyan]lua>[/bold cyan] ").strip()
                
                if not code:
                    continue
                    
                if code.lower() in ['exit', 'quit', 'q']:
                    console.print("[yellow]Goodbye![/yellow]")
                    break
                
                if code.lower() == 'help':
                    console.print("[dim]Available commands:[/dim]")
                    console.print("  [cyan]exit/quit/q[/cyan] - Exit REPL")
                    console.print("  [cyan]help[/cyan] - Show this help")
                    console.print("  [cyan]Any Lua code[/cyan] - Execute Lua command")
                    console.print()
                    continue
                
                logger.debug(f"Executing: {code}")
                
                # Execute the command
                result = conn.send_lua(code, context=context)
                if result.ok:
                    console.print(f"[green]→[/green] {result.output}")
                else:
                    console.print(f"[red]Error:[/red] {result.error}")
                    
            except KeyboardInterrupt:
                console.print("\n[yellow]Interrupted. Type 'exit' to quit.[/yellow]")
            except EOFError:
                console.print("\n[yellow]Goodbye![/yellow]")
                break
            except Exception as e:
                logger.exception(f"REPL execution error: {e}")
                console.print(f"[red]Error:[/red] {e}")
                
    finally:
        try:
            conn.close()
            logger.debug("REPL connection closed")
        except Exception as e:
            logger.warning(f"Error closing REPL connection: {e}")


@app.command()
def completion(
    ctx: typer.Context,
    shell: str = typer.Argument(..., help="Shell to generate completion for (bash, zsh, fish, powershell)"),
    install: bool = typer.Option(False, help="Install completion to shell profile"),
):
    """Generate shell completion script."""
    
    if shell not in ["bash", "zsh", "fish", "powershell"]:
        console.print(f"[red]Error:[/red] Unsupported shell '{shell}'. Supported: bash, zsh, fish, powershell")
        raise typer.Exit(1)
    
    try:
        if install:
            # Use typer's built-in completion installation
            console.print(f"[yellow]Installing {shell} completion...[/yellow]")
            # Let typer handle the installation
            from typer.completion import install
            install(shell=shell, prog_name="bngcli")
            console.print(f"[green]{shell.title()} completion installed![/green]")
            console.print("[yellow]Restart your shell or source your profile to activate[/yellow]")
        else:
            # Show instructions for manual installation
            console.print(f"[yellow]To install {shell} completion:[/yellow]")
            if shell == "powershell":
                console.print("```powershell")
                console.print("bngcli --install-completion powershell")
                console.print("```")
            else:
                console.print("```bash")
                console.print(f"bngcli --install-completion {shell}")
                console.print("```")
            console.print("\n[yellow]Or generate completion script:[/yellow]")
            console.print("```bash")
            console.print("bngcli --show-completion > completion_script")
            console.print(f"source completion_script  # Add to your {shell} profile")
            console.print("```")
    
    except Exception as e:
        logger.exception(f"Error with completion: {e}")
        console.print(f"[red]Error:[/red] {e}")
        console.print("[yellow]Try using typer's built-in completion directly:[/yellow]")
        console.print("```bash")
        console.print("bngcli --install-completion powershell")
        console.print("```")
        raise typer.Exit(1)


if __name__ == "__main__":  # pragma: no cover
    app()
