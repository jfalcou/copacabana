#!/usr/bin/env python3
##======================================================================================================================
##  SPDX-FileCopyrightText: Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
"""What tools/banner.py accepts, refuses, and writes, on a tree of sample files and on the checkout itself.

  python3 test/license-banner.py <copacabana source directory>
"""
import pathlib
import subprocess
import sys
import tempfile

from checks import cli, expect, report, run

# REUSE-IgnoreStart
BAR = "//" + "=" * 118
HASH = "##" + "=" * 118

SETTINGS = """version = 1

[[annotations]]
path = "**"
SPDX-FileCopyrightText = "{holder}"
SPDX-License-Identifier = "BSL-1.0"

[[annotations]]
path = "vendor/**"
precedence = "override"
SPDX-FileCopyrightText = "Someone Else"
SPDX-License-Identifier = "MIT"
"""

CPP = f"""{BAR}
/*
  SPDX-FileCopyrightText: KUMI Project Contributors
  SPDX-License-Identifier: BSL-1.0
*/
{BAR}
#pragma once
"""

OLD_CMAKE = f"""{HASH[:100]}
##  KUMI - Compact Tuple Tools
##  Copyright : KUMI Contributors & Maintainers
##  SPDX-License-Identifier: BSL-1.0
{HASH[:100]}
add_library(kumi INTERFACE)
"""

NEW_CMAKE = f"""{HASH}
##  SPDX-FileCopyrightText: KUMI Project Contributors
##  SPDX-License-Identifier: BSL-1.0
{HASH}
add_library(kumi INTERFACE)
"""

SHARED = """<!--
  Copyright : KUMI Project Contributors
  The header of every page of the site.
-->
<meta name="robots" content="index" />
"""

FILES = {
    "REUSE.toml": SETTINGS.format(holder="KUMI Project Contributors"),
    "include/kumi.hpp": CPP,
    "include/wrong_holder.hpp": CPP.replace("KUMI Project", "KUMI Contributors & Maintainers"),
    "CMakeLists.txt": OLD_CMAKE,
    "tools/run.py": "#!/usr/bin/env python3\nprint('run')\n",
    "doc/head.html": "<!-- Copyright : KUMI Project Contributors, SPDX-License-Identifier: BSL-1.0 -->\n<meta />\n",
    "doc/shared.html": SHARED,
    "vendor/CPM.cmake": "# MIT License\nset(CPM_VERSION 1)\n",
    "notes.md": "# Notes\n",
    "example/REUSE.toml": SETTINGS.format(holder="SAMPLE Project Contributors"),
    "example/sample.hpp": CPP.replace("KUMI", "SAMPLE"),
}


def main(root: str = ".") -> int:
    script = str(pathlib.Path(root).resolve() / "tools/banner.py")

    with tempfile.TemporaryDirectory() as where:
        for name, text in FILES.items():
            path = pathlib.Path(where, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

        def banner(*args):
            return run(sys.executable, script, *args, cwd=where)

        def read(name):
            return pathlib.Path(where, name).read_text(encoding="utf-8")

        out = banner("include/kumi.hpp", "example/sample.hpp", "vendor/CPM.cmake", "notes.md")
        expect("a file on the banner of its closest REUSE.toml passes, and an overridden or a Markdown file is skipped",
               out.returncode == 0 and not out.stdout, out.stdout)

        out = banner("include/wrong_holder.hpp")
        expect("another holder fails on the line of its tag",
               out.returncode == 1 and "include/wrong_holder.hpp:3:" in out.stdout, out.stdout)

        out = banner("CMakeLists.txt")
        expect("a banner of 100 columns with a tagline fails on its first bar",
               out.returncode == 1 and "CMakeLists.txt:1:" in out.stdout, out.stdout)

        latin = pathlib.Path(where, "include/latin.hpp")
        latin.write_bytes(b"#pragma once\n// caf\xe9\n")
        out = banner("include/latin.hpp", "include/wrong_holder.hpp")
        expect("a file that is not valid UTF-8 fails on the line of its first invalid byte, and the next is checked",
               out.returncode == 1 and "include/latin.hpp:2: not valid UTF-8, byte 0xe9" in out.stdout
               and "include/wrong_holder.hpp:3:" in out.stdout, out.stdout + out.stderr[-400:])

        out = banner("--fix", "include/latin.hpp")
        expect("--fix leaves unchanged a file that is not valid UTF-8",
               out.returncode == 1 and "include/latin.hpp:2: not valid UTF-8" in out.stdout
               and latin.read_bytes() == b"#pragma once\n// caf\xe9\n", out.stdout + out.stderr[-400:])

        out = banner("--fix", "CMakeLists.txt", "tools/run.py", "doc/head.html")
        expect("--fix replaces an old banner, and fails so that pre-commit shows the change",
               out.returncode == 1 and read("CMakeLists.txt") == NEW_CMAKE, read("CMakeLists.txt"))
        lines = read("tools/run.py").split("\n")
        expect("--fix writes the banner after a shebang", lines[0].startswith("#!") and lines[1] == HASH
               and lines[2] == "##  SPDX-FileCopyrightText: KUMI Project Contributors", lines[:5])
        lines = read("doc/head.html").split("\n")
        expect("--fix replaces a one-line HTML comment by a comment of four lines",
               lines[:5] == ["<!--", "  SPDX-FileCopyrightText: KUMI Project Contributors",
                             "  SPDX-License-Identifier: BSL-1.0", "-->", "<meta />"], lines)

        out = banner("--fix", "doc/shared.html")
        expect("--fix leaves to a hand a comment that has other text than the banner",
               out.returncode == 1 and "by hand" in out.stdout and read("doc/shared.html") == SHARED, out.stdout)

        out = banner(*[name for name in FILES if name not in ("doc/shared.html", "include/wrong_holder.hpp")])
        expect("every fixed file passes", out.returncode == 0, out.stdout)

    # REUSE-IgnoreEnd
    out = run(sys.executable, "-m", "doctest", script)
    expect("the doctests of the script pass", out.returncode == 0, out.stdout[-600:])

    tracked = subprocess.run(["git", "ls-files"], capture_output=True, text=True, cwd=root).stdout.split()
    out = run(sys.executable, script, *tracked, cwd=root)
    expect("every tracked file of copacabana passes", out.returncode == 0, out.stdout[-600:])

    return report("The license banner")


if __name__ == "__main__":
    cli(main)
