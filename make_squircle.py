#!/usr/bin/env python3
import argparse
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter


def remove_black_backdrop(img: Image.Image, tolerance: int = 25) -> Image.Image:
    """
    Removes a solid black background using corner-seeded flood fill so dark
    interior details (like pupils or shadows) remain opaque.
    """
    rgba = img.convert("RGBA")
    arr = np.array(rgba)

    if not np.all(arr[:, :, 3] == 255):
        return rgba

    rgb = rgba.convert("RGB")
    w, h = rgb.size
    marker = (255, 0, 255)
    for corner in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
        if max(rgb.getpixel(corner)) <= tolerance:
            ImageDraw.floodfill(rgb, corner, marker, thresh=tolerance)

    filled = np.array(rgb)
    is_bg = (filled[:, :, 0] == 255) & (filled[:, :, 1] == 0) & (filled[:, :, 2] == 255)

    alpha = np.where(is_bg, 0, 255).astype(np.uint8)
    alpha_img = Image.fromarray(alpha, mode="L").filter(ImageFilter.GaussianBlur(radius=0.8))
    arr[:, :, 3] = np.array(alpha_img)
    return Image.fromarray(arr)


def apply_vertical_gradient(
    img: Image.Image,
    top_highlight: float = 0.12,
    bottom_shade: float = 0.14,
) -> Image.Image:
    """
    Applies a smooth Belle UI-style top-to-bottom lighting gradient to the
    background layer (brighter at the top, subtly shaded at the bottom).
    """
    arr = np.array(img, dtype=np.float32)
    h = arr.shape[0]

    t = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None, None]
    light_shift = (1.0 - t) * (top_highlight * 255.0) - t * (bottom_shade * 255.0)

    arr[:, :, :3] = np.clip(arr[:, :, :3] + light_shift, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")


def shift_mask_clamped(mask: Image.Image, dx: int, dy: int) -> Image.Image:
    """
    Shifts a grayscale mask without wraparound artifacts (filling vacated edges with 0).
    """
    shifted = ImageChops.offset(mask, dx, dy)
    draw = ImageDraw.Draw(shifted)
    w, h = shifted.size
    if dy > 0:
        draw.rectangle([0, 0, w, dy], fill=0)
    elif dy < 0:
        draw.rectangle([0, h + dy, w, h], fill=0)
    if dx > 0:
        draw.rectangle([0, 0, dx, h], fill=0)
    elif dx < 0:
        draw.rectangle([w + dx, 0, w, h], fill=0)
    return shifted


def create_drop_shadow(
    alpha_mask: Image.Image,
    opacity: float = 0.35,
    blur_radius: float = 18.0,
    offset_y: int = 8,
) -> Image.Image:
    """
    Creates a soft, diffused drop shadow from a given alpha mask.
    """
    shadow_alpha = alpha_mask.point(lambda p: int(p * np.clip(opacity, 0.0, 1.0)))
    shifted_alpha = shift_mask_clamped(shadow_alpha, 0, offset_y)
    blurred_alpha = shifted_alpha.filter(ImageFilter.GaussianBlur(radius=blur_radius))

    shadow = Image.new("RGBA", alpha_mask.size, (0, 0, 0, 0))
    shadow.putalpha(blurred_alpha)
    return shadow


def apply_inner_shadow(
    img: Image.Image,
    mask: Image.Image,
    opacity: float = 0.32,
    blur_radius: float = 28.0,
    offset_y: int = 18,
    top_highlight: float = 0.22,
) -> Image.Image:
    """
    Applies a clay-like 3D inner shadow (and subtle top inner highlight)
    clipped strictly inside the squircle mask.
    """
    # 1. Inner bottom/perimeter shadow:
    # Shift the mask UP so the bottom & side edges of the original mask expose the shadow
    shifted_up = shift_mask_clamped(mask, 0, -offset_y)
    blurred_hole_dark = shifted_up.filter(ImageFilter.GaussianBlur(radius=blur_radius))
    # Invert so the outside of the shifted mask is dark, then clip to the original mask
    inv_dark = ImageChops.invert(blurred_hole_dark)
    inner_dark_alpha = ImageChops.multiply(inv_dark, mask)
    inner_dark_alpha = inner_dark_alpha.point(lambda p: int(p * np.clip(opacity, 0.0, 1.0)))

    dark_overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dark_overlay.putalpha(inner_dark_alpha)
    result = Image.alpha_composite(img, dark_overlay)

    # 2. Inner top highlight:
    # Shift the mask DOWN so the top edge exposes a soft overhead rim light
    if top_highlight > 0:
        shifted_down = shift_mask_clamped(mask, 0, int(round(offset_y * 0.85)))
        blurred_hole_light = shifted_down.filter(ImageFilter.GaussianBlur(radius=blur_radius * 0.85))
        inv_light = ImageChops.invert(blurred_hole_light)
        inner_light_alpha = ImageChops.multiply(inv_light, mask)
        inner_light_alpha = inner_light_alpha.point(lambda p: int(p * np.clip(top_highlight, 0.0, 1.0)))

        light_overlay = Image.new("RGBA", img.size, (255, 255, 255, 0))
        light_overlay.putalpha(inner_light_alpha)
        result = Image.alpha_composite(result, light_overlay)

    return result


def create_belle_squircle(
    foreground: str,
    background: str,
    output: str = "belle_squircle.png",
    size: int = 1024,
    padding: int = 48,
    n: float = 2.8,
    fg_scale: float = 1.0,
    fg_offset: tuple[int, int] = (0, 0),
    style: str = "gradient",
    gradient_strength: float = 1.0,
    fg_shadow: bool = False,
    fg_shadow_opacity: float = 0.35,
    fg_shadow_blur: float = 18.0,
    fg_shadow_offset_y: int = 8,
    inner_shadow: bool = True,
    inner_shadow_opacity: float = 0.32,
    inner_shadow_blur: float = 28.0,
    inner_shadow_offset_y: int = 18,
    inner_highlight_opacity: float = 0.22,
    outer_shadow: bool = False,
):
    scale_factor = size / 1024.0
    bg = Image.open(background).convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)

    if style == "gradient":
        bg = apply_vertical_gradient(
            bg,
            top_highlight=0.12 * gradient_strength,
            bottom_shade=0.14 * gradient_strength,
        )

    fg_raw = remove_black_backdrop(Image.open(foreground))

    # Scale and position foreground
    fg_size = int(size * fg_scale)
    fg_resized = fg_raw.resize((fg_size, fg_size), Image.Resampling.LANCZOS)
    fg_layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    paste_x = (size - fg_size) // 2 + fg_offset[0]
    paste_y = (size - fg_size) // 2 + fg_offset[1]
    fg_layer.paste(fg_resized, (paste_x, paste_y), fg_resized)

    # Composite optional ambient gradient shadow behind the foreground
    if fg_shadow:
        fg_shadow_layer = create_drop_shadow(
            fg_layer.getchannel("A"),
            opacity=fg_shadow_opacity,
            blur_radius=fg_shadow_blur * scale_factor,
            offset_y=int(round(fg_shadow_offset_y * scale_factor)),
        )
        bg = Image.alpha_composite(bg, fg_shadow_layer)

    combined = Image.alpha_composite(bg, fg_layer)

    # Generate anti-aliased superellipse (squircle) mask via 4x supersampling
    ss = 4
    hi_size = size * ss
    half = hi_size / 2.0
    radius = half - (padding * ss)

    y, x = np.ogrid[:hi_size, :hi_size]
    nx = np.abs((x - half) / radius)
    ny = np.abs((y - half) / radius)

    dist = (nx ** n) + (ny ** n)
    mask_hi = np.where(dist <= 1.0, 255, 0).astype(np.uint8)
    mask = Image.fromarray(mask_hi, mode="L").resize((size, size), Image.Resampling.LANCZOS)

    # Apply soft clay-like inner shadow & top rim glow inside the squircle border
    if inner_shadow:
        combined = apply_inner_shadow(
            combined,
            mask,
            opacity=inner_shadow_opacity,
            blur_radius=inner_shadow_blur * scale_factor,
            offset_y=int(round(inner_shadow_offset_y * scale_factor)),
            top_highlight=inner_highlight_opacity,
        )

    # Optional legacy sharp edge bevel
    if style == "bevel":
        shifted_up = shift_mask_clamped(mask, 0, -int(size * 0.012))
        shifted_down = shift_mask_clamped(mask, 0, int(size * 0.014))

        top_edge = ImageChops.subtract(mask, shifted_down)
        bottom_edge = ImageChops.subtract(mask, shifted_up)

        highlight = Image.new("RGBA", (size, size), (255, 255, 255, 65))
        shade = Image.new("RGBA", (size, size), (0, 0, 0, 75))

        combined = Image.composite(
            Image.alpha_composite(combined, highlight),
            combined,
            top_edge.filter(ImageFilter.GaussianBlur(2)),
        )
        combined = Image.composite(
            Image.alpha_composite(combined, shade),
            combined,
            bottom_edge.filter(ImageFilter.GaussianBlur(3)),
        )

    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))

    if outer_shadow:
        drop = create_drop_shadow(
            mask,
            opacity=0.35,
            blur_radius=16.0 * scale_factor,
            offset_y=int(round(15 * scale_factor)),
        )
        canvas = Image.alpha_composite(canvas, drop)

    icon = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    icon.paste(combined, (0, 0), mask)
    canvas = Image.alpha_composite(canvas, icon)
    canvas.save(output, "PNG")
    print(f"Saved (inner_shadow={inner_shadow}, fg_shadow={fg_shadow}): {output}")


def main():
    parser = argparse.ArgumentParser(
        description="Combine a foreground and background into a Belle UI squircle icon."
    )
    parser.add_argument("-f", "--foreground", required=True, help="Path to foreground image")
    parser.add_argument("-b", "--background", required=True, help="Path to background image")
    parser.add_argument("-o", "--output", default="belle_squircle.png", help="Output PNG path")
    parser.add_argument("--size", type=int, default=1024, help="Output width/height in pixels (default: 1024)")
    parser.add_argument("--padding", type=int, default=48, help="Outer transparent margin in pixels (default: 48)")
    parser.add_argument(
        "-n", "--exponent", type=float, default=2.8,
        help="Squircle curve exponent (default: 2.8 to match Belle UI curvature)"
    )
    parser.add_argument("--scale", type=float, default=1.0, help="Foreground scale multiplier (default: 1.0)")
    parser.add_argument("--offset-x", type=int, default=0, help="Horizontal foreground offset in pixels")
    parser.add_argument("--offset-y", type=int, default=0, help="Vertical foreground offset in pixels")
    parser.add_argument(
        "--style", choices=["gradient", "bevel", "none"], default="gradient",
        help="Surface lighting finish: 'gradient' (default), 'bevel' (sharp edge lip), or 'none'"
    )
    parser.add_argument(
        "--gradient-strength", type=float, default=1.0,
        help="Multiplier for the vertical gradient intensity when using --style gradient (default: 1.0)"
    )

    # Foreground gradient shadow flags
    parser.add_argument(
        "--fg-shadow", action="store_true",
        help="Add a soft gradient drop shadow around the foreground element"
    )
    parser.add_argument(
        "--fg-shadow-opacity", type=float, default=0.35,
        help="Opacity of the foreground shadow from 0.0 to 1.0 (default: 0.35)"
    )
    parser.add_argument(
        "--fg-shadow-blur", type=float, default=18.0,
        help="Blur radius of the foreground shadow at 1024px scale (default: 18.0)"
    )
    parser.add_argument(
        "--fg-shadow-offset-y", type=int, default=8,
        help="Vertical offset of the foreground shadow at 1024px scale (default: 8)"
    )

    # Inner border shadow (clay pillow) flags
    parser.add_argument(
        "--no-inner-shadow", action="store_true",
        help="Disable the soft inner border shadow and top rim highlight"
    )
    parser.add_argument(
        "--inner-shadow-opacity", type=float, default=0.32,
        help="Darkness/opacity of the inner bottom/side shadow from 0.0 to 1.0 (default: 0.32)"
    )
    parser.add_argument(
        "--inner-shadow-blur", type=float, default=28.0,
        help="Blur softness of the inner shadow at 1024px scale (default: 28.0)"
    )
    parser.add_argument(
        "--inner-shadow-offset-y", type=int, default=18,
        help="Upward reach/thickness of the inner bottom shadow at 1024px scale (default: 18)"
    )
    parser.add_argument(
        "--inner-highlight-opacity", type=float, default=0.22,
        help="Intensity of the soft white inner highlight along the top edge (default: 0.22)"
    )

    # Optional outer shadow
    parser.add_argument(
        "--outer-shadow", action="store_true",
        help="Enable a subtle outer drop shadow behind the squircle (off by default)"
    )

    args = parser.parse_args()

    create_belle_squircle(
        foreground=args.foreground,
        background=args.background,
        output=args.output,
        size=args.size,
        padding=args.padding,
        n=args.exponent,
        fg_scale=args.scale,
        fg_offset=(args.offset_x, args.offset_y),
        style=args.style,
        gradient_strength=args.gradient_strength,
        fg_shadow=args.fg_shadow,
        fg_shadow_opacity=args.fg_shadow_opacity,
        fg_shadow_blur=args.fg_shadow_blur,
        fg_shadow_offset_y=args.fg_shadow_offset_y,
        inner_shadow=not args.no_inner_shadow,
        inner_shadow_opacity=args.inner_shadow_opacity,
        inner_shadow_blur=args.inner_shadow_blur,
        inner_shadow_offset_y=args.inner_shadow_offset_y,
        inner_highlight_opacity=args.inner_highlight_opacity,
        outer_shadow=args.outer_shadow,
    )


if __name__ == "__main__":
    main()
