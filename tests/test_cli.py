"""Smoke test for the offline CLI demo."""

from __future__ import annotations

from ccxt_example.cli import main


def test_cli_runs(capsys) -> None:  # type: ignore[no-untyped-def]
    assert main() == 0
    out = capsys.readouterr().out
    assert "best bid" in out
    assert "SMA" in out
    assert "RSI" in out
    assert "placed order" in out
    assert "portfolio" in out
    assert "scan" in out
    assert "paper" in out
