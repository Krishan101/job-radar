"""Load and validate config.yaml."""
from datetime import date
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import yaml

ADAPTERS = {"simplify_json", "speedyapply_md", "jobright_md"}
TYPES = {"internship", "full_time"}


class ConfigError(Exception):
    pass


def load_config(path="config.yaml"):
    try:
        cfg = yaml.safe_load(Path(path).read_text())
    except FileNotFoundError:
        raise ConfigError(f"config file not found: {path}")
    except yaml.YAMLError as e:
        raise ConfigError(f"invalid YAML in {path}: {e}")
    if not isinstance(cfg, dict):
        raise ConfigError(f"{path} must be a mapping")

    for key in ("timezone", "sources"):
        if key not in cfg:
            raise ConfigError(f"missing key: {key}")
    try:
        ZoneInfo(cfg["timezone"])
    except (ZoneInfoNotFoundError, ValueError):
        raise ConfigError(f"unknown timezone: {cfg['timezone']}")
    cfg.setdefault("fuzzy_window_days", 7)
    cfg.setdefault("exclude_title_keywords", [])
    sr = cfg.get("site_repo")
    if sr is not None and (not isinstance(sr, str) or sr.count("/") != 1):
        raise ConfigError(f"site_repo must be owner/name, got {sr!r}")
    sd = cfg.get("start_date")
    if sd is not None and not isinstance(sd, date):
        raise ConfigError(f"start_date must be YYYY-MM-DD, got {sd!r}")

    sources = cfg["sources"]
    if not isinstance(sources, list) or not sources:
        raise ConfigError("sources must be a non-empty list")
    seen = set()
    for i, s in enumerate(sources):
        where = f"sources[{i}]"
        for key in ("id", "repo", "adapter"):
            if not s.get(key):
                raise ConfigError(f"{where}: missing {key}")
        where = f"source {s['id']}"
        if s["id"] in seen:
            raise ConfigError(f"{where}: duplicate id")
        seen.add(s["id"])
        if s["adapter"] not in ADAPTERS:
            raise ConfigError(f"{where}: unknown adapter {s['adapter']!r}")
        if s["repo"].count("/") != 1:
            raise ConfigError(f"{where}: repo must be owner/name")
        if s["adapter"] == "speedyapply_md":
            files = s.get("files")
            if not isinstance(files, dict) or not files:
                raise ConfigError(f"{where}: needs files: {{path: type}}")
            bad = [t for t in files.values() if t not in TYPES]
        else:
            if not s.get("path"):
                raise ConfigError(f"{where}: missing path")
            bad = [] if s.get("type") in TYPES else [s.get("type")]
        if bad:
            raise ConfigError(f"{where}: type must be one of {sorted(TYPES)}, got {bad[0]!r}")
    return cfg


def source_files(source):
    """(path, type) pairs a source reads."""
    if "files" in source:
        return list(source["files"].items())
    return [(source["path"], source["type"])]
