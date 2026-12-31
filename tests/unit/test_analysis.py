import pytest

from intent_alignment.evidence.analysis import parse_git_diff


class TestParseGitDiff:
    @pytest.mark.parametrize("diff", [None, "", " \r\n", 42, ["+not a diff"]])
    def test_missing_or_non_string_diff(self, diff):
        assert parse_git_diff(diff) == {"added": 0, "removed": 0, "total": 0, "files": 0}

    def test_counts_content_immediately_after_headers(self):
        diff = (
            "diff --git a/a.py b/a.py\n"
            "--- a/a.py\n"
            "+++ b/a.py\n"
            "@@ -1 +1,2 @@\n"
            "-old\n"
            "+new\n"
            "+more\n"
        )
        assert parse_git_diff(diff) == {"added": 2, "removed": 1, "total": 3, "files": 1}

    def test_multiple_hunks_and_files_with_context(self):
        diff = (
            "diff --git a/a.py b/a.py\n"
            "--- a/a.py\n"
            "+++ b/a.py\n"
            "@@ -1,2 +1,2 @@\n"
            " unchanged\n"
            "-old\n"
            "+new\n"
            "@@ -9 +8,0 @@\n"
            "-removed\n"
            "diff --git a/b.py b/b.py\n"
            "new file mode 100644\n"
            "--- /dev/null\n"
            "+++ b/b.py\n"
            "@@ -0,0 +1,2 @@\n"
            "+first\n"
            "+second\n"
            "\\ No newline at end of file\n"
        )
        counts = parse_git_diff(diff)
        assert counts["files"] == 2
        assert counts["added"] == 3
        assert counts["removed"] == 2
        assert counts["total"] == counts["added"] + counts["removed"]

    def test_rename_without_edits_still_counts_as_a_file(self):
        diff = (
            "diff --git a/old.py b/new.py\n"
            "similarity index 100%\n"
            "rename from old.py\n"
            "rename to new.py\n"
        )
        assert parse_git_diff(diff) == {"added": 0, "removed": 0, "total": 0, "files": 1}
