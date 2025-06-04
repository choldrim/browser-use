import os
import types
import sys
from pathlib import Path
import importlib.metadata
import tomllib
from click.testing import CliRunner

# Provide stub for uuid_extensions and disable telemetry before importing CLI
sys.modules.setdefault('uuid_extensions', types.SimpleNamespace(uuid7str=lambda: 'test-id'))
os.environ['ANONYMIZED_TELEMETRY'] = 'False'

# Ensure repository root is on the Python path so browser_use can be imported
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import browser_use.cli as cli

# Load package version from pyproject
pyproject_path = Path(__file__).resolve().parents[2] / 'pyproject.toml'
PROJECT_VERSION = tomllib.loads(pyproject_path.read_text())['project']['version']


def test_cli_version(monkeypatch):
    """CLI should print the package version and exit."""
    monkeypatch.setattr(importlib.metadata, 'version', lambda pkg: PROJECT_VERSION)
    runner = CliRunner()
    result = runner.invoke(cli.main, ['--version'])
    assert result.exit_code == 0
    assert PROJECT_VERSION in result.output.strip()


def test_cli_loads_config(monkeypatch, tmp_path, capsys):
    """CLI should create user config when none exists."""
    monkeypatch.setattr(cli, 'USER_CONFIG_DIR', tmp_path / 'config_dir')
    monkeypatch.setattr(cli, 'USER_CONFIG_FILE', tmp_path / 'config_dir' / 'config.json')
    monkeypatch.setattr(cli, 'CHROME_PROFILES_DIR', tmp_path / 'profiles')
    monkeypatch.setattr(cli, 'USER_DATA_DIR', tmp_path / 'profiles' / 'default')
    cli.USER_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    cli.USER_DATA_DIR.mkdir(parents=True, exist_ok=True)

    # Prevent logging handlers from closing the captured stdio streams
    import logging
    monkeypatch.setattr(logging.StreamHandler, 'close', lambda self: None)

    async def dummy_interface(config):
        return None

    monkeypatch.setattr(cli, 'textual_interface', dummy_interface)

    runner = CliRunner()
    with capsys.disabled():
        with runner.isolated_filesystem():
            result = runner.invoke(cli.main, [])
    assert result.exit_code == 0
    assert cli.USER_CONFIG_FILE.exists()


def test_cli_prompt(monkeypatch):
    """Running with --prompt should call run_prompt_mode."""
    captured = {}

    async def fake_run_prompt_mode(prompt: str, ctx, debug: bool = False):
        captured['prompt'] = prompt

    monkeypatch.setattr(cli, 'run_prompt_mode', fake_run_prompt_mode)

    runner = CliRunner()
    result = runner.invoke(cli.main, ['--prompt', 'hello-world'])
    assert result.exit_code == 0
    assert captured['prompt'] == 'hello-world'
