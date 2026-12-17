# Cards and unfurling {#cards-and-unfurling}

A card is the preview that Mastodon, Slack, and similar sites show for a link to the documentation site. It shows a
title, one line of description, and an image.

The title and the description are specific to the project, and the tags contain absolute URLs of the published site,
so each project writes them in a `head.html`. The image is `card.png`. Both files go beside the `Doxyfile`.

## Tags

`head.html` contains the [Open Graph](https://ogp.me/) tags of the card.
[`copa_setup_doxygen`](@ref copa_setup_doxygen) inserts them into the HTML header at configure time. Without
`head.html`, the `<head>` is unchanged. For a site at `https://example.org/mylib/`:

```html
<meta name="description" content="What the library does, in one line" />
<link rel="canonical" href="https://example.org/mylib/" />
<meta property="og:title" content="MYLIB - What it is" />
<meta property="og:description" content="What the library does, in one line" />
<meta property="og:type" content="website" />
<meta property="og:url" content="https://example.org/mylib/" />
<meta property="og:image" content="https://example.org/mylib/card.png" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:image" content="https://example.org/mylib/card.png" />
```

## Image

`card.png` is 730 by 382 pixels and shows the project logo, with the name beside it in the theme's dark color.

The **COPACABANA** script `tools/make-card.py` draws the card as an SVG from a logo (SVG or raster) and the colors
passed to `copa_setup_doxygen`:

| Argument | Value | Default |
|---|---|---|
| first | path of the logo | none |
| second | name written on the card, usually the project in capitals | none |
| `--hue` | `COLOR_HUE` of `copa_setup_doxygen` | `220` |
| `--saturation` | `COLOR_SATURATION` of `copa_setup_doxygen` | `39` |
| `--lightness` | `COLOR_LIGHTNESS` of `copa_setup_doxygen` | `45` |
| `--output` | path of the SVG | `card.svg` |

The SVG needs only Python. The script converts the SVG to a PNG of the same name with the first of `rsvg-convert`,
`resvg`, or `inkscape` on the `PATH`. Without one, it points to its header comment, whose commands make the PNG by hand:

```bash
npx @resvg/resvg-js-cli doc/card.svg doc/card.png
```

Commit the PNG beside the `Doxyfile`, and add this line after its `@INCLUDE` to copy it to the site:

```
HTML_EXTRA_FILES      += card.png
```

## Example

Run the script from the project root, with `COPACABANA_SOURCE_DIR` set to a **COPACABANA** checkout, such as
`_deps/copacabana-src` in a build tree configured with CPM:

```bash
python3 "$COPACABANA_SOURCE_DIR/tools/make-card.py" doc/logo.svg MYLIB \
        --hue 293 --saturation 40 --lightness 45 --output doc/card.svg
```

## Notes

- Every URL, including the image, must be absolute: the site that unfurls a link fetches each URL from its servers,
  which cannot resolve a relative path.
- Every page gets the same tags, with `canonical` and `og:url` set to the site root.
- Doxygen expands `$` keywords such as `$title` in the HTML header, so it alters any `$` in `head.html`.
- `head.html` is read at configure time, and a build does not reconfigure: rerun `cmake` after changing it.
- The name on the card has the `--primary-dark-color` of the site, whose lightness is `COLOR_LIGHTNESS` minus 20.
  `make-card.py` raises that lightness to at least 25 and the site does not, so with a `COLOR_LIGHTNESS` below 45 the
  name is lighter on the card than on the site.
- No build step regenerates the PNG or reads the SVG.
