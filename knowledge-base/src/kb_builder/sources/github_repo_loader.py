"""
GitHub repository loader for interview dataset sources.

Clones each repo in interview_sources.yaml to:
  data/raw/external/github/<owner>__<repo>/

Commit hash is locked at first ingest and written to _manifest.json.
Subsequent runs verify the hash and skip if unchanged (idempotent).
GIT_LFS_SKIP_SMUDGE=1 is always set to avoid pulling large binary assets.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any

import structlog
import yaml

from kb_builder.sources.repo_manifest import RepoManifest, detect_license

log = structlog.get_logger()

_DEFAULT_CONFIG = Path("configs/interview_sources.yaml")
_DEFAULT_CLONE_ROOT = Path("data/raw/external/github")


def _repo_dir_name(repo_name: str) -> str:
    """Convert 'owner/repo' → 'owner__repo' for safe directory naming."""
    return repo_name.replace("/", "__")


def _run_git(args: list[str], cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess:
    env = {**os.environ, "GIT_LFS_SKIP_SMUDGE": "1"}
    result = subprocess.run(
        ["git"] + args,
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        env=env,
    )
    if check and result.returncode != 0:
        raise RuntimeError(f"git {args[0]} failed:\n{result.stderr}")
    return result


def _get_head_commit(repo_path: Path) -> str:
    result = _run_git(["rev-parse", "HEAD"], cwd=repo_path)
    return result.stdout.strip()


def sync_repos(
    config_path: Path = _DEFAULT_CONFIG,
    clone_root: Path = _DEFAULT_CLONE_ROOT,
    manifest_path: Path | None = None,
) -> RepoManifest:
    """
    Clone / verify all GitHub repos listed in interview_sources.yaml.
    Returns the updated manifest.
    """
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    repos: list[dict[str, Any]] = config.get("github_repos", [])

    if manifest_path is None:
        manifest_path = clone_root / "_manifest.json"

    manifest = RepoManifest(path=manifest_path)
    clone_root.mkdir(parents=True, exist_ok=True)

    for repo_cfg in repos:
        repo_name: str = repo_cfg["name"]
        clone_url: str = repo_cfg["clone_url"]
        branch: str = repo_cfg.get("branch", "main")
        dir_name = _repo_dir_name(repo_name)
        repo_path = clone_root / dir_name

        existing = manifest.get(repo_name)

        if repo_path.exists():
            # Repo already present — verify commit hash
            current_hash = _get_head_commit(repo_path)
            if existing and existing.commit_hash == current_hash:
                log.info("repo.up_to_date", repo=repo_name, hash=current_hash[:8])
                continue
            elif existing and existing.commit_hash != current_hash:
                log.warning(
                    "repo.hash_mismatch",
                    repo=repo_name,
                    expected=existing.commit_hash[:8],
                    actual=current_hash[:8],
                )
                # Restore to locked commit
                try:
                    _run_git(["fetch", "--depth", "1", "origin", existing.commit_hash], cwd=repo_path)
                    _run_git(["checkout", existing.commit_hash], cwd=repo_path)
                    log.info("repo.restored_to_locked_hash", repo=repo_name)
                except RuntimeError as exc:
                    log.error("repo.restore_failed", repo=repo_name, error=str(exc))
                continue
            else:
                # No manifest entry yet — record existing clone
                current_hash = _get_head_commit(repo_path)
        else:
            # Fresh clone
            log.info("repo.cloning", repo=repo_name, url=clone_url, branch=branch)
            try:
                _run_git(
                    ["clone", "--depth", "1", "--branch", branch, clone_url, str(repo_path)]
                )
            except RuntimeError as exc:
                log.error("repo.clone_failed", repo=repo_name, error=str(exc))
                continue
            current_hash = _get_head_commit(repo_path)
            log.info("repo.cloned", repo=repo_name, hash=current_hash[:8])

        # Detect license
        license_type, license_file = detect_license(repo_path)
        log.info("repo.license", repo=repo_name, license=license_type)

        manifest.set(
            repo=repo_name,
            commit_hash=current_hash,
            local_path=str(repo_path),
            license_type=license_type,
            license_file=license_file,
        )

    manifest.save()
    return manifest


def iter_markdown_files(
    repo_name: str,
    clone_root: Path = _DEFAULT_CLONE_ROOT,
    config_path: Path = _DEFAULT_CONFIG,
) -> list[Path]:
    """
    Return all .md file paths for a given repo, respecting include/exclude_paths from config.

    Patterns support:
      - "**/*.md"     recursive match (any .md anywhere)
      - "README.md"   exact filename match (any depth)
      - "docs/**"     any path under docs/
    """
    import fnmatch

    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    repo_cfg = next((r for r in config["github_repos"] if r["name"] == repo_name), None)
    if repo_cfg is None:
        raise ValueError(f"Repo {repo_name!r} not found in config")

    repo_path = clone_root / _repo_dir_name(repo_name)
    include_patterns: list[str] = repo_cfg.get("include_paths", ["**/*.md"])
    exclude_patterns: list[str] = repo_cfg.get("exclude_paths", [])

    all_md: list[Path] = list(repo_path.rglob("*.md"))

    def matches_pattern(rel: str, pattern: str) -> bool:
        """
        Match a relative path against a glob pattern.
        Handles `**` by checking both full path and basename for simple patterns.
        """
        # Normalise separators
        rel = rel.replace("\\", "/")
        # If pattern starts with **/, try matching the suffix against tail
        if pattern.startswith("**/"):
            suffix = pattern[3:]
            # Match any file ending with the suffix
            return fnmatch.fnmatch(rel, pattern) or fnmatch.fnmatch(rel.split("/")[-1], suffix)
        # Plain filename pattern (e.g. "README.md") — match basename only
        if "/" not in pattern:
            return fnmatch.fnmatch(rel.split("/")[-1], pattern)
        return fnmatch.fnmatch(rel, pattern)

    def matches_any(path: Path, patterns: list[str]) -> bool:
        rel = str(path.relative_to(repo_path)).replace("\\", "/")
        return any(matches_pattern(rel, pat) for pat in patterns)

    included = [p for p in all_md if matches_any(p, include_patterns)]
    excluded = {p for p in included if matches_any(p, exclude_patterns)}
    return [p for p in included if p not in excluded]
