from typer.testing import CliRunner
from bngcli.cli import app

runner = CliRunner()


def test_version():
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert "bngcli version" in result.stdout


def test_send_connection_error(monkeypatch):
    # Force connection error by monkeypatching Connection.connect to raise
    from bngcli import cli

    class DummyConn(cli.Connection):  # type: ignore
        def connect(self):  # noqa: D401
            raise cli.BeamNGConnectionError("fail")

    monkeypatch.setattr(cli, "Connection", DummyConn)
    result = runner.invoke(app, ["send", "return 1+1"])   # no beamng running
    assert result.exit_code == 1
    assert "Connection error" in result.stdout
