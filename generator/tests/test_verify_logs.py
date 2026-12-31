from __future__ import annotations

import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parents[2] / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from verify_m3 import bad_log_lines, is_bad_log_line  # noqa: E402


KNOWN_WIN32_LINE = (
    "[12:34:56] [Server thread/WARN]: oshi.ffm.platform.windows.Win32Exception: "
    "Failed to query process performance data: 0x00000057 (87)"
)


def test_known_oshi_win32_exception_is_ignored():
    assert not is_bad_log_line(KNOWN_WIN32_LINE)
    assert bad_log_lines("Starting minecraft server\n" + KNOWN_WIN32_LINE + "\nDone") == []


def test_other_exceptions_still_fail():
    line = "[12:34:56] [Server thread/ERROR]: java.lang.NullPointerException: boom"
    assert is_bad_log_line(line)
    assert bad_log_lines(line) == [line]


def test_partial_win32_marker_does_not_hide_other_exceptions():
    line = (
        "[12:34:56] [Server thread/ERROR]: java.lang.IllegalStateException: "
        "0x00000057 (87)"
    )
    assert is_bad_log_line(line)


def test_block_and_palette_errors_still_fail():
    for text in (
        "Unknown block state: minecraft:not_a_block",
        "Failed to parse block state minecraft:oak_slab[type=sideways]",
        "Could not parse palette entry",
        "Invalid block state in chunk",
        "Missing palette entry",
        "Error loading block state definition",
    ):
        assert is_bad_log_line(text), text
