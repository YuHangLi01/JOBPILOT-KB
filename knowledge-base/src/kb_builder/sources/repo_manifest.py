"""
Manifest management for GitHub repos cloned as raw interview sources.

The manifest is stored at data/raw/external/github/_manifest.json.
Each entry records:
  - repo name
  - commit hash locked at first ingest
  - clone timestamp
  - detected license type
  - local clone path

Downstream reproducibility: always checkout the locked commit hash,
never use the branch HEAD after first ingest.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Optional

import structlog

log = structlog.get_logger()

DEFAULT_MANIFEST_PATH = Path("data/raw/external/github/_manifest.json")


class RepoManifestEntry:
    def __init__(
        self,
        repo: str,
        commit_hash: str,
        cloned_at: str,
        local_path: str,
        license_type: str = "No License Found",
        license_file: Optional[str] = None,
    ) -> None:
        self.repo = repo
        self.commit_hash = commit_hash
        self.cloned_at = cloned_at
        self.local_path = local_path
        self.license_type = license_type
        self.license_file = license_file

    def to_dict(self) -> dict:
        return {
            "repo": self.repo,
            "commit_hash": self.commit_hash,
            "cloned_at": self.cloned_at,
            "local_path": self.local_path,
            "license_type": self.license_type,
            "license_file": self.license_file,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "RepoManifestEntry":
        return cls(
            repo=d["repo"],
            commit_hash=d["commit_hash"],
            cloned_at=d["cloned_at"],
            local_path=d["local_path"],
            license_type=d.get("license_type", "No License Found"),
            license_file=d.get("license_file"),
        )


class RepoManifest:
    """Read/write the _manifest.json file."""

    def __init__(self, path: Path = DEFAULT_MANIFEST_PATH) -> None:
        self.path = path
        self._entries: dict[str, RepoManifestEntry] = {}
        if path.exists():
            self._load()

    def _load(self) -> None:
        data = json.loads(self.path.read_text(encoding="utf-8"))
        for item in data:
            entry = RepoManifestEntry.from_dict(item)
            self._entries[entry.repo] = entry

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        entries = [e.to_dict() for e in self._entries.values()]
        self.path.write_text(json.dumps(entries, indent=2, ensure_ascii=False), encoding="utf-8")
        log.info("manifest.saved", path=str(self.path), count=len(entries))

    def get(self, repo: str) -> Optional[RepoManifestEntry]:
        return self._entries.get(repo)

    def set(
        self,
        repo: str,
        commit_hash: str,
        local_path: str,
        license_type: str = "No License Found",
        license_file: Optional[str] = None,
    ) -> RepoManifestEntry:
        entry = RepoManifestEntry(
            repo=repo,
            commit_hash=commit_hash,
            cloned_at=datetime.now(UTC).isoformat(),
            local_path=local_path,
            license_type=license_type,
            license_file=license_file,
        )
        self._entries[repo] = entry
        return entry

    def all(self) -> list[RepoManifestEntry]:
        return list(self._entries.values())


# ---------------------------------------------------------------------------
# License detection helpers
# ---------------------------------------------------------------------------

_LICENSE_FILENAMES = [
    "LICENSE", "LICENSE.md", "LICENSE.txt", "LICENSE.rst",
    "COPYING", "COPYING.md", "COPYING.txt",
]

_LICENSE_KEYWORDS = {
    "MIT": ["mit license", "permission is hereby granted, free of charge"],
    "Apache-2.0": ["apache license", "version 2.0", "apache-2.0"],
    "GPL-3.0": ["gnu general public license", "version 3"],
    "GPL-2.0": ["gnu general public license", "version 2"],
    "CC-BY-4.0": ["creative commons attribution 4.0"],
    "CC-BY-SA-4.0": ["creative commons attribution-sharealike"],
    "CC0-1.0": ["cc0", "public domain dedication"],
    "BSD-2-Clause": ["redistribution and use in source and binary forms"],
    "BSD-3-Clause": ["neither the name", "redistribution and use in source"],
}


def detect_license(repo_path: Path) -> tuple[str, Optional[str]]:
    """
    Scan repo root for a license file and return (license_type, file_path).
    Returns ("No License Found", None) if nothing is found.
    """
    for name in _LICENSE_FILENAMES:
        candidate = repo_path / name
        if candidate.exists():
            preview = candidate.read_text(encoding="utf-8", errors="ignore")[:500].lower()
            for license_type, keywords in _LICENSE_KEYWORDS.items():
                if all(kw.lower() in preview for kw in keywords[:1]):
                    return license_type, str(candidate.relative_to(repo_path))
            # File exists but unrecognised
            return "Unknown License", str(candidate.relative_to(repo_path))
    return "No License Found", None
