"""
Tests for the GitHub repo loader and manifest.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from kb_builder.sources.repo_manifest import (
    RepoManifest,
    detect_license,
)


class TestRepoManifest:
    def test_save_and_load(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "_manifest.json"
            manifest = RepoManifest(path=path)
            manifest.set(
                repo="owner/repo",
                commit_hash="abc123",
                local_path="/tmp/owner__repo",
                license_type="MIT",
                license_file="LICENSE",
            )
            manifest.save()

            # Load fresh instance
            loaded = RepoManifest(path=path)
            entry = loaded.get("owner/repo")
            assert entry is not None
            assert entry.commit_hash == "abc123"
            assert entry.license_type == "MIT"

    def test_missing_manifest_returns_none(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "nonexistent.json"
            manifest = RepoManifest(path=path)
            assert manifest.get("anything") is None

    def test_all_returns_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "_manifest.json"
            manifest = RepoManifest(path=path)
            manifest.set("repo1/a", "hash1", "/path1")
            manifest.set("repo2/b", "hash2", "/path2")
            manifest.save()

            loaded = RepoManifest(path=path)
            assert len(loaded.all()) == 2

    def test_overwrites_existing_entry(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "_manifest.json"
            manifest = RepoManifest(path=path)
            manifest.set("owner/repo", "old_hash", "/old")
            manifest.set("owner/repo", "new_hash", "/new")
            assert manifest.get("owner/repo").commit_hash == "new_hash"


class TestDetectLicense:
    def test_detects_mit(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            license_path = Path(tmpdir) / "LICENSE"
            license_path.write_text(
                "MIT License\nPermission is hereby granted, free of charge, to any person",
                encoding="utf-8",
            )
            license_type, file = detect_license(Path(tmpdir))
            assert license_type == "MIT"
            assert file == "LICENSE"

    def test_detects_apache(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            license_path = Path(tmpdir) / "LICENSE"
            license_path.write_text(
                "Apache License Version 2.0\nApache-2.0\n",
                encoding="utf-8",
            )
            license_type, _ = detect_license(Path(tmpdir))
            assert license_type == "Apache-2.0"

    def test_no_license_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            license_type, file = detect_license(Path(tmpdir))
            assert license_type == "No License Found"
            assert file is None

    def test_unknown_license(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            license_path = Path(tmpdir) / "LICENSE"
            license_path.write_text(
                "Custom proprietary license terms go here. All rights reserved.",
                encoding="utf-8",
            )
            license_type, _ = detect_license(Path(tmpdir))
            assert license_type == "Unknown License"


class TestIterMarkdownFiles:
    def test_returns_md_files_only(self) -> None:
        """Verify exclude patterns filter out README.md."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Mock config
            config_content = f"""
github_repos:
  - name: "test/repo"
    clone_url: "https://github.com/test/repo.git"
    branch: "main"
    content_type: "interview_narrative"
    relevance: "high"
    topics: []
    include_paths: ["**/*.md"]
    exclude_paths: ["README.md"]
kaggle_datasets: []
hf_datasets: []
ingestion_targets:
  total_raw: 10
  synthetic_max: 5
qa_merge_window:
  min: 3
  max: 5
"""
            config_path = Path(tmpdir) / "sources.yaml"
            config_path.write_text(config_content, encoding="utf-8")

            repo_dir = Path(tmpdir) / "test__repo"
            repo_dir.mkdir()
            (repo_dir / "README.md").write_text("# Readme", encoding="utf-8")
            (repo_dir / "interview1.md").write_text("# Interview", encoding="utf-8")
            (repo_dir / "notes.txt").write_text("notes", encoding="utf-8")

            from kb_builder.sources.github_repo_loader import iter_markdown_files
            files = iter_markdown_files("test/repo", clone_root=Path(tmpdir), config_path=config_path)

        names = [f.name for f in files]
        assert "README.md" not in names
        assert "interview1.md" in names
        assert "notes.txt" not in names
