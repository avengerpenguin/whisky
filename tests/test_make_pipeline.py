import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path


class TestMakePipeline:
    def test_all_builds_nested_stubs_and_is_idempotent(self, tmp_path):
        root = Path(__file__).resolve().parent.parent
        shutil.copy(root / "makefile", tmp_path / "makefile")
        shutil.copy(root / "FLAVOUR_VOCABULARY.md", tmp_path)
        (tmp_path / "generation").mkdir()
        shutil.copy(root / "generation" / "make_spec.py", tmp_path / "generation")
        shutil.copy(root / "generation" / "buy_urls.py", tmp_path / "generation")
        (tmp_path / "generation" / "generator.py").write_text(
            'import json, sys\nprint("Article: " + json.load(sys.stdin)["prompt"])\n'
        )
        names = ["Brand Name/Whisky #1: 40% Whisky.md", "Another Brand/Second Whisky.md"]
        for name in names:
            stub = tmp_path / "Stubs" / name
            stub.parent.mkdir(parents=True, exist_ok=True)
            stub.write_text(f"Title: {name}\n")

        def make():
            return subprocess.run(["make", "all"], cwd=tmp_path, check=True,
                                  capture_output=True, text=True)

        make()
        articles = [tmp_path / "Whisky" / name for name in names]
        for article, name in zip(articles, names):
            assert f"Title: {name}" in article.read_text()
            assert (tmp_path / "Specs" / Path(name).with_suffix(".json")).is_file()
        times = [article.stat().st_mtime_ns for article in articles]
        make()
        assert [article.stat().st_mtime_ns for article in articles] == times

        (tmp_path / "generation" / "generator.py").write_text(
            'print("NEEDS_REVIEW: uncertain release")\n'
        )
        result = subprocess.run(["make", "-B", "all"], cwd=tmp_path,
                                capture_output=True, text=True)
        assert result.returncode != 0
        assert "NEEDS_REVIEW: uncertain release" in result.stderr
        assert [article.stat().st_mtime_ns for article in articles] == times

    def test_spec_with_spaces_and_updated_stub(self):
        root = Path(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            work = Path(tmp)
            shutil.copy(root / "makefile", work / "makefile")
            vocabulary = work / "FLAVOUR_VOCABULARY.md"
            shutil.copy(root / vocabulary.name, vocabulary)
            (work / "generation").mkdir()
            shutil.copy(root / "generation" / "make_spec.py", work / "generation")
            shutil.copy(root / "generation" / "buy_urls.py", work / "generation")
            stub = work / "Stubs" / "Brand Name" / "Whisky Title.md"
            stub.parent.mkdir(parents=True)
            stub.write_text("Title: First\n")
            target = "Specs/Brand Name/Whisky Title.json"

            def make():
                return subprocess.run(["make", target], cwd=work, check=True,
                                      capture_output=True, text=True)

            make()
            spec = work / target
            assert "Title: First" in json.loads(spec.read_text())["prompt"]
            assert "up to date" in make().stdout
            stub.write_text("Title: Updated\n")
            timestamp = spec.stat().st_mtime + 2
            os.utime(stub, (timestamp, timestamp))
            make()
            assert "Title: Updated" in json.loads(spec.read_text())["prompt"]

            with vocabulary.open("a", encoding="utf-8") as output:
                output.write("\n| ginger | `ginger` | gingery | — |\n")
            timestamp = spec.stat().st_mtime + 2
            os.utime(vocabulary, (timestamp, timestamp))
            make()
            assert "; ginger\n" in json.loads(spec.read_text())["prompt"]
