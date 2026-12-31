import csv
import json
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
STRINGS_SEARCHER_DIR = PROJECT_ROOT / "src" / "strings_searcher"
sys.path.append(str(STRINGS_SEARCHER_DIR))

import strings_search  # noqa: E402


@pytest.fixture
def sample_file(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    path = workspace / "sample.txt"
    path.write_text(
        "abcdedf\n"
        "ab cd\n"
        "abcdcd\n"
        "abc4de\n"
        "abc*de\n"
        "abc7387438de\n",
        encoding="utf-8",
    )
    return path


class TestConfig:
    def test_context_before_string_is_normalized(self, tmp_path):
        config_path = tmp_path / "config.json"
        config_path.write_text(
            json.dumps({
                "strings": ["abc"],
                "directories": ["."],
                "context_before": "anchor",
            }),
            encoding="utf-8",
        )
        config = strings_search.load_config(str(config_path))
        assert config["context_before"] == ["anchor"]

    def test_context_before_empty_string_is_normalized(self, tmp_path):
        config_path = tmp_path / "config.json"
        config_path.write_text(
            json.dumps({"strings": ["abc"], "directories": ["."], "context_before": ""}),
            encoding="utf-8",
        )
        config = strings_search.load_config(str(config_path))
        assert config["context_before"] == []

    def test_context_before_invalid_type_raises(self, tmp_path):
        config_path = tmp_path / "config.json"
        config_path.write_text(
            json.dumps({"strings": ["abc"], "directories": ["."], "context_before": 123}),
            encoding="utf-8",
        )
        with pytest.raises(RuntimeError):
            strings_search.load_config(str(config_path))

    def test_non_string_element_raises(self, tmp_path):
        config_path = tmp_path / "config.json"
        config_path.write_text(
            json.dumps({"strings": ["abc", 1], "directories": ["."]}),
            encoding="utf-8",
        )
        with pytest.raises(RuntimeError):
            strings_search.load_config(str(config_path))


class TestMatching:
    def test_validate_regex(self):
        assert strings_search.validate_regex([r"abc\d+", r"[invalid"]) == [r"[invalid"]

    def test_search_literal(self, sample_file):
        matches = strings_search.search_in_file(str(sample_file), ["abc*de", "abcdedf"])
        assert matches == [("abcdedf", 1), ("abc*de", 5)]

    def test_search_regex_precompiled(self, sample_file):
        matchers = strings_search.compile_matchers([r"abc\d+de", r"ab cd"], use_regex=True)
        matches = strings_search.search_in_file(str(sample_file), matchers, use_regex=True)
        assert matches == [("ab cd", 2), ("abc4de", 4), ("abc7387438de", 6)]

    def test_context_finds_nearest_match_after_anchor(self, sample_file):
        context = strings_search.compile_matchers(["abc4de"], use_regex=False)
        matches = strings_search.search_in_file_with_context(
            str(sample_file), ["abc*de", "abcdedf"], context, use_regex=False
        )
        assert matches == [("abc*de", 5)]

    def test_context_multiple_anchors_and_no_following_match(self, sample_file):
        context = strings_search.compile_matchers(["abc4de", "abc7387438de"], use_regex=False)
        matches = strings_search.search_in_file_with_context(
            str(sample_file), ["abc*de", "abcdedf"], context, use_regex=False
        )
        # abc4de -> 第5行 abc*de；abc7387438de 在第6行之后没有匹配
        assert matches == [("abc*de", 5)]

    def test_context_same_line_counts(self, tmp_path):
        path = tmp_path / "same_line.txt"
        path.write_text("prefix anchor suffix target\n", encoding="utf-8")
        context = strings_search.compile_matchers(["anchor"], use_regex=False)
        matches = strings_search.search_in_file_with_context(
            str(path), ["target"], context, use_regex=False
        )
        assert matches == [("target", 1)]

    def test_context_deduplicates_shared_match(self, tmp_path):
        path = tmp_path / "dedup.txt"
        path.write_text("anchor1\nanchor2\ntarget\n", encoding="utf-8")
        context = strings_search.compile_matchers(["anchor1", "anchor2"], use_regex=False)
        matches = strings_search.search_in_file_with_context(
            str(path), ["target"], context, use_regex=False
        )
        assert matches == [("target", 3)]

    def test_context_regex_mode(self, sample_file):
        context = strings_search.compile_matchers([r"abc4de"], use_regex=True)
        matchers = strings_search.compile_matchers([r"abc\*de"], use_regex=True)
        matches = strings_search.search_in_file_with_context(
            str(sample_file), matchers, context, use_regex=True
        )
        assert matches == [(r"abc*de", 5)]

    def test_context_no_anchor_returns_empty(self, sample_file):
        context = strings_search.compile_matchers(["not_exist"], use_regex=False)
        matches = strings_search.search_in_file_with_context(
            str(sample_file), ["abc*de"], context, use_regex=False
        )
        assert matches == []


class TestBinaryDetection:
    def test_binary_with_null_byte(self, tmp_path):
        path = tmp_path / "binary.bin"
        path.write_bytes(b"\x00\x01\x02abc\x00")
        assert strings_search.is_binary_file(str(path)) is True

    def test_binary_with_control_chars(self, tmp_path):
        path = tmp_path / "control.bin"
        path.write_bytes(b"\x01\x02\x03\x04\x05\x06" * 10)
        assert strings_search.is_binary_file(str(path)) is True

    def test_text_file_is_not_binary(self, sample_file):
        assert strings_search.is_binary_file(str(sample_file)) is False

    def test_empty_file_is_not_binary(self, tmp_path):
        path = tmp_path / "empty.txt"
        path.write_bytes(b"")
        assert strings_search.is_binary_file(str(path)) is False


class TestEndToEnd:
    def _run_main(self, tmp_path, config, extra_args=None):
        config_path = tmp_path / "config.json"
        config_path.write_text(json.dumps(config), encoding="utf-8")
        output_path = tmp_path / "out.csv"
        argv = [
            "strings_search.py",
            "-c", str(config_path),
            "-o", str(output_path),
        ]
        if extra_args:
            argv.extend(extra_args)
        old_argv = sys.argv
        sys.argv = argv
        try:
            code = strings_search.main()
        finally:
            sys.argv = old_argv
        return code, output_path

    def test_e2e_default_mode(self, tmp_path, sample_file):
        code, output = self._run_main(
            tmp_path,
            {"strings": ["abc*de"], "directories": [str(sample_file.parent)], "ignore_dirs": []},
        )
        assert code == 0
        with open(output, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
        assert rows[0] == ["String", "File", "Line"]
        assert rows[1:] == [["abc*de", str(sample_file), "5"]]
        assert len(rows) == 2

    def test_e2e_context_mode(self, tmp_path, sample_file):
        code, output = self._run_main(
            tmp_path,
            {
                "strings": ["abc*de", "abcdedf"],
                "directories": [str(sample_file.parent)],
                "context_before": ["abc4de", "abc7387438de"],
                "ignore_dirs": [],
            },
        )
        assert code == 0
        with open(output, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
        assert rows[1:] == [["abc*de", str(sample_file), "5"]]

    def test_e2e_skips_binary_files(self, tmp_path, sample_file):
        binary = sample_file.parent / "data.bin"
        binary.write_bytes(b"abc*de\x00binary\n")
        code, output = self._run_main(
            tmp_path,
            {
                "strings": ["abc*de"],
                "directories": [str(sample_file.parent)],
                "ignore_dirs": [],
            },
        )
        assert code == 0
        with open(output, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
        assert rows[1:] == [["abc*de", str(sample_file), "5"]]

    def test_e2e_invalid_regex(self, tmp_path):
        code, _ = self._run_main(
            tmp_path,
            {"strings": ["[invalid"], "directories": [str(tmp_path)]},
            extra_args=["--regex"],
        )
        assert code == 1

    def test_e2e_invalid_workers(self, tmp_path):
        code, _ = self._run_main(
            tmp_path,
            {"strings": ["abc"], "directories": [str(tmp_path)]},
            extra_args=["--workers", "0"],
        )
        assert code == 1
