"""生成 NekoClick 品牌图标（PNG / ICO）。

设计：深蓝渐变圆角方块 + 白色猫头剪影 + 白色鼠标指针（蓝色描边）。
使用 4 倍超采样后缩小，保证 16px 小图标依然干净。

用法：python packaging/make_icon.py
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
RESOURCES = ROOT / "nekoclick" / "resources"

SUPERSAMPLE = 2048
OUTPUT_SIZE = 512

WHITE = (255, 255, 255, 255)
DEEP_BLUE = (13, 71, 161, 255)
MID_BLUE = (21, 101, 192, 255)
PINK = (244, 143, 177, 255)
GLOW = (100, 181, 246, 70)


def vertical_gradient(size: int, top: tuple, bottom: tuple) -> Image.Image:
    gradient = Image.new("RGB", (1, size))
    pixels = gradient.load()
    for y in range(size):
        ratio = y / max(1, size - 1)
        pixels[0, y] = (
            round(top[0] + (bottom[0] - top[0]) * ratio),
            round(top[1] + (bottom[1] - top[1]) * ratio),
            round(top[2] + (bottom[2] - top[2]) * ratio),
        )
    return gradient.resize((size, size), Image.Resampling.BILINEAR)


def build_icon() -> Image.Image:
    size = SUPERSAMPLE
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    background = vertical_gradient(size, (33, 150, 243), DEEP_BLUE).convert("RGBA")

    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, size - 1, size - 1), radius=int(size * 0.225), fill=255
    )
    canvas.paste(background, (0, 0), mask)

    draw = ImageDraw.Draw(canvas, "RGBA")

    unit = size / 1024.0  # 设计稿按 1024 绘制

    def p(x: float, y: float) -> tuple[int, int]:
        return (int(x * unit), int(y * unit))

    # 猫耳（外耳白色、内耳粉色）
    draw.polygon([p(300, 470), p(240, 205), p(470, 335)], fill=WHITE)
    draw.polygon([p(724, 470), p(784, 205), p(554, 335)], fill=WHITE)
    draw.polygon([p(318, 430), p(288, 280), p(410, 350)], fill=PINK)
    draw.polygon([p(706, 430), p(736, 280), p(614, 350)], fill=PINK)

    # 猫头
    draw.ellipse([p(258, 340), p(766, 800)], fill=WHITE)

    # 眼睛
    draw.ellipse([p(395, 500), p(480, 600)], fill=DEEP_BLUE)
    draw.ellipse([p(544, 500), p(629, 600)], fill=DEEP_BLUE)
    draw.ellipse([p(412, 518), p(439, 545)], fill=(255, 255, 255, 235))
    draw.ellipse([p(561, 518), p(588, 545)], fill=(255, 255, 255, 235))

    # 鼻子与嘴
    draw.polygon([p(486, 625), p(538, 625), p(512, 660)], fill=PINK)
    draw.line([p(512, 660), p(512, 683)], fill=DEEP_BLUE, width=int(7 * unit))
    draw.line([p(512, 683), p(482, 702)], fill=DEEP_BLUE, width=int(7 * unit))
    draw.line([p(512, 683), p(542, 702)], fill=DEEP_BLUE, width=int(7 * unit))

    # 鼠标指针（白色填充 + 深蓝描边），放在右下角避免遮住五官
    cursor = [
        p(610, 648),
        p(610, 960),
        p(695, 880),
        p(760, 1008),
        p(808, 985),
        p(745, 862),
        p(850, 862),
    ]
    draw.polygon(cursor, fill=WHITE)
    draw.line(cursor + [cursor[0]], fill=DEEP_BLUE, width=int(16 * unit), joint="curve")

    # 点击涟漪（指针下方两条弧线）
    for radius in (46, 74):
        center = p(610, 960)
        r = int(radius * unit)
        draw.arc(
            (center[0] - r, center[1] - r, center[0] + r, center[1] + r),
            start=300,
            end=120,
            fill=(255, 255, 255, 150),
            width=int(8 * unit),
        )

    return canvas.resize((OUTPUT_SIZE, OUTPUT_SIZE), Image.Resampling.LANCZOS)


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    RESOURCES.mkdir(parents=True, exist_ok=True)
    image = build_icon()

    png_path = ASSETS / "nekoclick.png"
    image.save(png_path)
    image.save(RESOURCES / "nekoclick_icon.png")

    ico_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    ico_path = ASSETS / "nekoclick.ico"
    image.save(ico_path, sizes=ico_sizes)
    image.save(RESOURCES / "nekoclick_icon.ico", sizes=ico_sizes)

    print(f"已生成：{png_path}")
    print(f"已生成：{ico_path}")
    print(f"已生成：{RESOURCES / 'nekoclick_icon.ico'}")


if __name__ == "__main__":
    main()
