# belle-squircle

A command-line tool that composites separate foreground and background images into mathematically accurate superellipse (`|x|^n + |y|^n = 1`) squircle icons with Belle UI-style vertical lighting, clay inner border shadows, and foreground drop shadows.

*This tool was 100% vibeslopped by Google Search AI Mode*

## Features

- **Exact Superellipse Masking:** Uses 4x supersampled anti-aliasing and a configurable exponent (`-n`) to produce smooth, bowed-out squircle edges rather than standard rounded rectangles.
- **Automatic Black Backdrop Removal:** Corner-seeded flood fill knocks out solid black backgrounds on foreground assets while preserving dark interior details.
- **Clay Inner Border Shadow:** Applies a soft, diffused inner bottom/side shadow and overhead top rim glow clipped cleanly inside the squircle silhouette.
- **Foreground Drop Shadow:** Casts an ambient gradient shadow behind the foreground element onto the background layer.
- **Vertical Lighting Gradient:** Adds subtle top-to-bottom shading across the background surface.

## Installation

Install directly from the project directory in editable mode:

```bash
pip install -e .
```

Or install as a standalone CLI tool using `pipx` or `uv`:

```bash
pipx install .
# or
uv tool install .
```

## Quick Start

```bash
make-squircle -f foreground.png -b background.png --fg-shadow -o icon.png
```

## CLI Options

### Core Inputs & Geometry
| Flag | Default | Description |
| :--- | :--- | :--- |
| `-f`, `--foreground` | *(required)* | Path to the foreground image (PNG with transparency or solid black backdrop). |
| `-b`, `--background` | *(required)* | Path to the background image. |
| `-o`, `--output` | `belle_squircle.png` | Destination path for the rendered PNG icon. |
| `--size` | `1024` | Output canvas width and height in pixels. |
| `--padding` | `48` | Transparent outer margin around the squircle in pixels. |
| `-n`, `--exponent` | `2.8` | Superellipse curve exponent (`2.0` = circle, `~2.8–3.2` = Belle squircle, `4.0+` = iOS). |

### Foreground Placement & Shadow
| Flag | Default | Description |
| :--- | :--- | :--- |
| `--scale` | `1.0` | Scale multiplier for the foreground element. |
| `--offset-x` | `0` | Horizontal pixel offset for the foreground. |
| `--offset-y` | `0` | Vertical pixel offset for the foreground. |
| `--fg-shadow` | `False` | Enable a soft gradient drop shadow behind the foreground. |
| `--fg-shadow-opacity` | `0.35` | Opacity of the foreground shadow (`0.0` to `1.0`). |
| `--fg-shadow-blur` | `18.0` | Blur radius of the foreground shadow (scaled relative to `1024px`). |
| `--fg-shadow-offset-y` | `8` | Downward vertical offset of the foreground shadow (scaled relative to `1024px`). |

### Surface Shading & Inner Border Shadow
| Flag | Default | Description |
| :--- | :--- | :--- |
| `--style` | `gradient` | Background surface finish: `gradient`, `bevel`, or `none`. |
| `--gradient-strength` | `1.0` | Intensity multiplier for the vertical top-to-bottom gradient. |
| `--no-inner-shadow` | `False` | Disable the clay-like inner border shadow and top rim highlight. |
| `--inner-shadow-opacity` | `0.32` | Opacity of the inner bottom/side shadow (`0.0` to `1.0`). |
| `--inner-shadow-blur` | `28.0` | Blur softness of the inner shadow (scaled relative to `1024px`). |
| `--inner-shadow-offset-y` | `18` | Inward reach of the inner bottom shadow (scaled relative to `1024px`). |
| `--inner-highlight-opacity` | `0.22` | Intensity of the soft white inner highlight along the top edge (`0.0` to `1.0`). |
| `--outer-shadow` | `False` | Enable a subtle outer drop shadow beneath the squircle. |

## Examples

**Custom inner shadow depth and foreground shadow:**
```bash
make-squircle \
  -f foreground.png \
  -b background.png \
  --fg-shadow \
  --fg-shadow-opacity 0.4 \
  --inner-shadow-opacity 0.36 \
  --inner-shadow-blur 32 \
  -o custom_icon.png
```

**Exporting a 512px icon with slightly tighter squircle corners and no inner shadow:**
```bash
make-squircle \
  -f foreground.png \
  -b background.png \
  --size 512 \
  -n 3.1 \
  --no-inner-shadow \
  -o flat_icon.png
```

## License

This project is released into the public domain under [The Unlicense](LICENSE).
