"""Portable storage for settings and named profiles.

Everything lands as JSON in userdata/ next to the executable. No %APPDATA%,
no registry - the folder can be carried around.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from dataclasses import asdict, fields

from . import paths
from .model import Candidate, Config, Content, Setup
from .version import VERSION

HISTORY_MAX = 5


def _read_json(path: Path) -> dict[str, Any]:
    try:
        with path.open(encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_json(path: Path, data: dict[str, Any]) -> bool:
    try:
        tmp = path.with_suffix(path.suffix + ".tmp")
        with tmp.open("w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)
        tmp.replace(path)
        return True
    except OSError:
        return False


# --------------------------------------------------------------------------- #
# Settings (last state)
# --------------------------------------------------------------------------- #
def load_settings(content: Content) -> Config:
    raw = _read_json(paths.settings_file())
    if not raw.get("config"):
        return Config.default(content)
    return Config.from_dict(raw["config"], content)


def save_settings(cfg: Config) -> bool:
    raw = _read_json(paths.settings_file())
    raw.update({"version": VERSION, "config": cfg.to_dict()})
    return _write_json(paths.settings_file(), raw)


def load_app_settings() -> dict[str, Any]:
    """Settings of the app itself (not of a roll), e.g. the game folder."""
    app = _read_json(paths.settings_file()).get("app")
    return app if isinstance(app, dict) else {}


def save_app_settings(app: dict[str, Any]) -> bool:
    raw = _read_json(paths.settings_file())
    raw["version"] = VERSION
    raw["app"] = app
    return _write_json(paths.settings_file(), raw)


# --------------------------------------------------------------------------- #
# Profiles
# --------------------------------------------------------------------------- #
# --------------------------------------------------------------------------- #
# Roll history
# --------------------------------------------------------------------------- #
def _only_known(cls, raw: dict[str, Any]) -> dict[str, Any]:
    """Drop keys the class does not have - older files stay readable."""
    names = {f.name for f in fields(cls)}
    return {k: v for k, v in raw.items() if k in names}


def load_history() -> list[Setup]:
    """The last rolls, newest first. A broken entry is skipped, not fatal."""
    out: list[Setup] = []
    for raw in _read_json(paths.history_file()).get("rolls", [])[:HISTORY_MAX]:
        try:
            cand = Candidate(**_only_known(Candidate, raw["candidate"]))
            data = _only_known(Setup, raw)
            data["candidate"] = cand
            out.append(Setup(**data))
        except (KeyError, TypeError, ValueError):
            continue
    return out


def save_history(rolls: list[Setup]) -> bool:
    return _write_json(paths.history_file(),
                       {"version": VERSION,
                        "rolls": [asdict(s) for s in rolls[:HISTORY_MAX]]})


def load_profiles() -> dict[str, dict[str, Any]]:
    raw = _read_json(paths.profiles_file())
    profiles = raw.get("profiles")
    return profiles if isinstance(profiles, dict) else {}


def save_profiles(profiles: dict[str, dict[str, Any]]) -> bool:
    return _write_json(paths.profiles_file(),
                       {"version": VERSION, "profiles": profiles})


def put_profile(name: str, cfg: Config) -> bool:
    profiles = load_profiles()
    profiles[name] = cfg.to_dict()
    return save_profiles(profiles)


def get_profile(name: str, content: Content) -> Config | None:
    raw = load_profiles().get(name)
    return Config.from_dict(raw, content) if raw else None


def delete_profile(name: str) -> bool:
    profiles = load_profiles()
    if name not in profiles:
        return False
    del profiles[name]
    return save_profiles(profiles)


def export_all(path: Path, cfg: Config) -> bool:
    return _write_json(path, {"tool": "spirit-island-randomizer",
                              "version": VERSION,
                              "current": cfg.to_dict(),
                              "profiles": load_profiles()})


def import_all(path: Path, content: Content) -> tuple[int, Config | None]:
    """Merge profiles. Returns: (number imported, current config)."""
    raw = _read_json(path)
    incoming = raw.get("profiles") or {}
    if incoming:
        profiles = load_profiles()
        profiles.update(incoming)
        save_profiles(profiles)
    current = Config.from_dict(raw["current"], content) if raw.get("current") else None
    return len(incoming), current
