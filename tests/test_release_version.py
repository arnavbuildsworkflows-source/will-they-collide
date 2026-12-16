import subprocess

import pytest

from will_they_collide.outputs import release_version


def git(root, *args):
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    subprocess.run(["git", "-C", str(root), *identity, *args], check=True, capture_output=True)


def test_exact_tag_or_unreleased_and_clean_tree_required(tmp_path):
    git(tmp_path, "init", "-q")
    (tmp_path / "a").write_text("1")
    git(tmp_path, "add", "a")
    git(tmp_path, "commit", "-qm", "one")
    assert release_version(tmp_path, demo=False) == "unreleased"
    git(tmp_path, "tag", "v9.0.0")
    assert release_version(tmp_path, demo=False) == "v9.0.0"
    (tmp_path / "a").write_text("2")
    with pytest.raises(RuntimeError, match="commit"):
        release_version(tmp_path, demo=False)
    assert release_version(tmp_path, demo=True) == "demo"
