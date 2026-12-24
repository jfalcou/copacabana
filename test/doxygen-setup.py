#!/usr/bin/env python3
##======================================================================================================================
##  SPDX-FileCopyrightText: Copacabana Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
"""What base.doxyfile and base.html are supposed to have produced, checked against a site it generates.

Read the output rather than the configuration: a setting can be right and still not reach the page, and what ships is
the page.

  python3 test/doxygen-setup.py <copacabana source directory>
"""
import collections
import colorsys
import pathlib
import re
import shutil
import tempfile

from checks import cli, expect, report, run


def inspect(out):
    out = pathlib.Path(out)
    index = (out / "index.html").read_text(encoding="utf-8")

    # The navigation menu is built at load time by doxygen's own menu.js, and it is what carries the button that
    # replaces the sidebar on a narrow screen. No menu.js, no way to navigate below 768px.
    expect("menu.js is generated", (out / "menu.js").is_file())
    expect("index.html loads menu.js", 'src="menu.js"' in index)
    expect("menu.js builds the hamburger", "main-menu-btn" in (out / "menu.js").read_text(encoding="utf-8")
           if (out / "menu.js").is_file() else False)

    # doxygen-awesome-sidebar-only overrides doxygen-awesome, so it only works after it. Reversed, the header renders
    # broken and nothing reports it.
    # head.html is copied into the generated head, and nothing is emitted without it. What has to hold either way
    # is that the placeholder never reaches the page: an unsubstituted @VAR@ in a <head> is invisible until someone
    # views the source, which is how the corner went two months pointing at a literal.
    expect("no placeholder survives into the head", "@COPA_" not in index)

    # The corner is the only link on the page that has to carry a value from outside doxygen, and doxygen expands
    # $(VAR) in a Doxyfile but never in a header. It read as a literal on every published site for two months.
    # There is no corner at all when the project said nowhere it lives, which is deliberate. What must not happen is
    # a corner carrying something other than a URL.
    corner = re.search(r'<a href="([^"]*)"[^>]*class="github-corner"', index)
    if corner:
        expect("the github corner links somewhere", corner.group(1).startswith("http"), corner.group(1))

    expect("the logo links to the main page", 'id="projectlogo"><a href="index.html"><img' in index)
    expect("the pages load MathJax 4", "/mathjax@4/" in index)
    expect("the pages load and start the light and dark switch",
           'src="doxygen-awesome-darkmode-toggle.js"' in index and "DoxygenAwesomeDarkModeToggle.init()" in index
           and (out / "doxygen-awesome-darkmode-toggle.js").is_file())

    sheets = [pathlib.Path(h).name for h in re.findall(r'<link[^>]*href="([^"]+\.css)"', index)]
    awesome = [s for s in sheets if s.startswith("doxygen-awesome")]
    expect("both awesome stylesheets are linked", len(awesome) == 2, str(awesome))
    expect("sidebar-only comes after doxygen-awesome",
           awesome == ["doxygen-awesome.css", "doxygen-awesome-sidebar-only.css"], str(awesome))

    # The godbolt button reads what copa_setup_doxygen declared rather than what a header hard-coded.
    config = out / "godbolt-config.js"
    expect("godbolt-config.js is generated", config.is_file())
    if config.is_file():
        text = config.read_text(encoding="utf-8")
        for name in ("GODBOLT_LIBRARIES", "GODBOLT_COMPILER", "GODBOLT_OPTIONS"):
            expect(f"{name} is defined", re.search(rf"const {name}\s*=", text) is not None)
    expect("index.html loads it before godbolt.js",
           index.find("godbolt-config.js") < index.find('src="godbolt.js"') if "godbolt.js" in index else False)

    # filter.py rewrites the detail namespace before doxygen parses it, so none of it can reach a page. A leak here
    # means the filter did not run at all.
    pages = list(out.glob("*.html"))
    expect("pages were generated", len(pages) > 1, f"{len(pages)} page(s)")
    leaks = [p.name for p in pages if re.search(r"\b_::\w", p.read_text(encoding="utf-8"))]
    expect("no detail namespace reaches a page", not leaks, ", ".join(leaks))

    scripts = re.findall(r'<script[^>]*src="([^":]+)"', index)
    expect("every script of a page is on the site", scripts and all((out / s).is_file() for s in scripts),
           ", ".join(s for s in scripts if not (out / s).is_file()))
    for name, holder in (("doxygen-awesome", "jothepro"), ("highlight", "Ivan Sagalaev")):
        text = out / f"{name}.LICENSE.txt"
        expect(f"the site has the license text of {name}",
               text.is_file() and holder in text.read_text(encoding="utf-8"))
    expect("a CMake block comes after its language", any(
        '<div data-language="cmake"></div><div class="fragment">' in p.read_text(encoding="utf-8") for p in pages))

    # doxygen tints the widgets it generates, doxygen-awesome reads its own hsl() variables, and the two used to be
    # written by hand in two files they drift, and the stylesheet is what the reader sees.
    css = (out / "color.css").read_text(encoding="utf-8") if (out / "color.css").is_file() else ""
    declared = re.search(r"hsl\(\s*(\d+)", css)
    expect("color.css is generated and names a hue", declared is not None)
    if declared:
        wanted = int(declared.group(1))
        hues = collections.Counter()
        for hex6 in re.findall(r"#([0-9a-fA-F]{6})", (out / "doxygen.css").read_text(encoding="utf-8")):
            r, g, b = (int(hex6[i:i + 2], 16) for i in (0, 2, 4))
            hue, _, sat = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
            if sat > 0.05:
                hues[round(hue * 360)] += 1
        seen = hues.most_common(1)[0][0] if hues else None
        expect(f"doxygen is tinted the hue color.css asks for ({wanted})",
               seen is not None and abs(seen - wanted) <= 2, f"{seen}")

    custom = (out / "custom.css").read_text(encoding="utf-8") if (out / "custom.css").is_file() else ""
    expect("custom.css colors terminal output in both modes",
           all(f".ansi-{c}" in custom for c in ("bold", "green", "red", "yellow"))
           and re.search(r"html\.dark-mode\s*\{[^}]*--ansi-green", custom) is not None)

    # The panel doxygen puts on the right of every page, which this fleet does not want.
    examples = (out / "examples.html").read_text(encoding="utf-8") if (out / "examples.html").is_file() else ""
    fragments = re.findall(r'<div class="fragment">(.*?)</div><!-- fragment -->', examples, flags=re.S)
    expect("@godbolt with a tag shows the tagged program without the banner above it",
           "tagged example" in examples and fragments and not any("SPDX" in code for code in fragments),
           fragments)

    expect("no page outline panel", "PageOutline" not in index and 'id="page-nav"' not in index)


def main(root: str = ".") -> int:
    """Generate the example documentation, then read what came out."""
    root = pathlib.Path(root).resolve()

    out = run("python3", f"{root}/copacabana/cmake/asset/filter.py", "--test", "--prefix", "example")
    expect("the examples of filter.py pass", out.stdout.startswith("Success"), out.stdout[-300:])

    with tempfile.TemporaryDirectory() as tmp:
        out = run("cmake", "-S", f"{root}/test/example", "-B", tmp, "-G", "Ninja",
                  f"-DCPM_COPACABANA_SOURCE={root}", "-DEXAMPLE_BUILD_TEST=OFF",
                  "-DEXAMPLE_BUILD_DOCUMENTATION=ON")
        if not expect("the example configures for documentation", out.returncode == 0, out.stderr[-300:]):
            return report("What the shared Doxygen setup produced")

        out = run("cmake", "--build", tmp, "--target", "example-doxygen")
        if not expect("doxygen runs", out.returncode == 0, out.stderr[-300:]):
            return report("What the shared Doxygen setup produced")

        site = pathlib.Path(tmp, "doxygen-output")
        inspect(site)
        expect("no LaTeX output is written", not (site / "latex").exists())
        expect("the godbolt configuration reaches the pages", (site / "godbolt-config.js").exists())

        out = run("python3", root / "tools/doxygen_pages.py", site)
        expect("the built pages have no fault doxygen_pages.py reports", out.returncode == 0, out.stdout[-300:])
        (site / "dropped.html").write_text('<div class="contents"><div class="PageDoc"><p>See @ref nothing.</p>'
                                           '</div></div>', encoding="utf-8")
        out = run("python3", root / "tools/doxygen_pages.py", site)
        expect("a short page and a leftover @ref are reported",
               out.returncode == 1 and "dropped.html: 3 words" in out.stdout and "'@ref' left" in out.stdout,
               out.stdout[-300:])

        ## Everything a page loads has to come back from a build alone: what only generate time writes is lost the
        ## first time the output is cleaned, and the button disappears with nothing saying so.
        shutil.rmtree(site)
        out = run("cmake", "--build", tmp, "--target", "example-doxygen")
        expect("doxygen runs again on a cleaned output", out.returncode == 0, out.stderr[-300:])
        expect("the godbolt configuration comes back", (site / "godbolt-config.js").exists())

        copy = pathlib.Path(tmp, "copy")
        shutil.copytree(root / "test/example", copy / "test/example", ignore=shutil.ignore_patterns("build*"))
        shutil.copy(root / "test/assertions.cmake", copy / "test")
        (copy / "doc").mkdir()
        shutil.copy(root / "doc/logo.svg", copy / "doc")
        cmakelists = copy / "test/example/CMakeLists.txt"
        lighter = cmakelists.read_text(encoding="utf-8").replace("COLOR_LIGHTNESS 45)",
                                                              "COLOR_LIGHTNESS 30\n  HIDDEN_NAMESPACES internal)")
        cmakelists.write_text(lighter, encoding="utf-8")
        head = copy / "test/example/doc/head.html"
        head.write_text('<meta name="copa-head" content="first">\n', encoding="utf-8")
        (copy / "test/example/include/example").mkdir(parents=True)
        (copy / "test/example/include/example/symbols.hpp").write_text(
            "#pragma once\n/// The public namespace.\nnamespace example\n{\n  /// A public type.\n"
            "  struct copa_shown {};\n}\n/// The implementation namespace.\nnamespace example::internal\n{\n"
            "  /// An implementation type.\n  struct copa_hidden {};\n}\n/// A namespace left visible.\n"
            "namespace example::_\n{\n  /// A type left visible.\n  struct copa_visible {};\n}\n"
            "namespace example\n{\n  /// A public function.\n  void copa_use(internal::copa_hidden);\n}\n",
            encoding="utf-8")
        with (copy / "test/example/doc/Doxyfile").open("a", encoding="utf-8") as doxyfile:
            doxyfile.write("INPUT                 += ../include\nEXCLUDE_SYMBOLS        = $(DOXYGEN_EXCLUDED)\n")
        build = pathlib.Path(tmp, "copy-build")
        run("cmake", "-S", copy / "test/example", "-B", build, "-G", "Ninja", f"-DCPM_COPACABANA_SOURCE={root}",
            "-DEXAMPLE_BUILD_TEST=OFF", "-DEXAMPLE_BUILD_DOCUMENTATION=ON")
        run("cmake", "--build", build, "--target", "example-doxygen")
        head.write_text('<meta name="copa-head" content="second">\n', encoding="utf-8")
        out = run("cmake", "--build", build, "--target", "example-doxygen")
        index = (build / "doxygen-output/index.html").read_text(encoding="utf-8")
        expect("a change of head.html reaches the pages at the next build", 'content="second"' in index,
               out.stderr[-300:])
        pages = " ".join(p.read_text(encoding="utf-8") for p in (build / "doxygen-output").glob("*.html"))
        expect("a public type of include/ reaches the pages", "copa_shown" in pages)
        expect("EXCLUDE_SYMBOLS hides the namespace HIDDEN_NAMESPACES names", "copa_hidden" not in pages)
        expect("a signature shows a type of that namespace as implementation defined",
               "copa_use</b> (example_implementation_defined)" in pages)
        expect("HIDDEN_NAMESPACES replaces _", "copa_visible" in pages)

        css = (build / "doxygen-output/color.css").read_text(encoding="utf-8")
        hue, saturation, lightness = (int(v) for v in re.search(
            r"--primary-dark-color:\s*hsl\((\d+),\s*(\d+)%,\s*(\d+)%\)", css).groups())
        night = re.search(r"html:not\(\.light-mode\)\s*\{([^}]*)\}", css)
        text = f"--primary-dark-color: hsl({hue}, {saturation}%, 80%)"
        expect("the dark mode keeps the hue of the site", night is not None and text in night.group(1),
               night.group(1) if night else css)
        svg = pathlib.Path(tmp, "card.svg")
        run("python3", root / "tools/make-card.py", root / "doc/logo.svg", "EXAMPLE",
            "--hue", "75", "--saturation", "65", "--lightness", "30", "--output", svg)
        fill = re.search(r'<text[^>]*fill="#([0-9A-F]{6})"', svg.read_text(encoding="utf-8")).group(1)
        shade = "%02X%02X%02X" % tuple(round(c * 255) for c in colorsys.hls_to_rgb(hue / 360, lightness / 100,
                                                                                 saturation / 100))
        expect("the name on the card has the --primary-dark-color of the site", fill == shade, f"{fill} {shade}")

    return report("What the shared Doxygen setup produced")


if __name__ == "__main__":
    cli(main)
