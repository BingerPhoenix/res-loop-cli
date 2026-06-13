from loop import gitio


def test_commit_advances_head(tmp_path):
    repo = gitio.ensure_repo(tmp_path)
    git = gitio.GitIO(repo)
    git.branch("loop/test")

    (tmp_path / "a.md").write_text("one", encoding="utf-8")
    sha1 = git.commit("first", paths=["a.md"])

    (tmp_path / "a.md").write_text("two", encoding="utf-8")
    sha2 = git.commit("second", paths=["a.md"])

    assert sha1 != sha2
    assert len(git.log("loop/test")) == 2


def test_revert_working_tree_restores_files(tmp_path):
    repo = gitio.ensure_repo(tmp_path)
    git = gitio.GitIO(repo)
    git.branch("loop/test")

    artifact = tmp_path / "a.md"
    artifact.write_text("committed", encoding="utf-8")
    git.commit("baseline", paths=["a.md"])

    artifact.write_text("a bad candidate", encoding="utf-8")
    git.revert_working_tree(paths=["a.md"])

    assert artifact.read_text(encoding="utf-8") == "committed"
