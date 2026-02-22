"""
ScreenLens 아이콘 생성 스크립트.
assets/icon.ico 와 assets/icon.png 를 생성합니다.

디자인: 깔끔한 돋보기 (렌즈 링 + 손잡이)
각 ICO 크기를 개별 렌더링 → 축소 번짐 없음
"""
import math
import os
from PIL import Image, ImageDraw

OUT_DIR = os.path.dirname(os.path.abspath(__file__))

COLOR_BG    = (22, 22, 42, 255)     # 어두운 남색 배경
COLOR_LENS  = (120, 190, 255, 255)  # 밝은 파랑


def make_icon_at_size(size: int) -> Image.Image:
    """지정 크기로 돋보기 아이콘을 직접 렌더링 (축소 없음)."""
    img  = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # 배경
    corner_r = max(3, size // 6)
    draw.rounded_rectangle([0, 0, size - 1, size - 1],
                           radius=corner_r, fill=COLOR_BG)

    # 비율 계산
    lw = max(2, round(size * 0.11))   # 선 두께: 크기의 11%
    cx = round(size * 0.40)           # 렌즈 중심 X
    cy = round(size * 0.40)           # 렌즈 중심 Y
    r  = round(size * 0.28)           # 렌즈 반지름

    # 렌즈 링 (굵은 외곽선만)
    draw.ellipse([cx - r, cy - r, cx + r, cy + r],
                 outline=COLOR_LENS, width=lw)

    # 손잡이 (45도 방향)
    angle       = math.radians(45)
    handle_len  = round(size * 0.24)
    x1 = round(cx + (r - lw // 2) * math.cos(angle))
    y1 = round(cy + (r - lw // 2) * math.sin(angle))
    x2 = round(cx + (r + handle_len) * math.cos(angle))
    y2 = round(cy + (r + handle_len) * math.sin(angle))

    draw.line([(x1, y1), (x2, y2)], fill=COLOR_LENS, width=lw)

    # 손잡이 끝 둥근 마감
    hw = lw // 2
    draw.ellipse([x2 - hw, y2 - hw, x2 + hw, y2 + hw], fill=COLOR_LENS)

    return img


if __name__ == "__main__":
    # PNG (256px)
    main = make_icon_at_size(256)
    png_path = os.path.join(OUT_DIR, "icon.png")
    main.save(png_path)
    print(f"PNG saved: {png_path}")

    # ICO — 각 크기를 직접 그려서 저장 (LANCZOS 축소 없음)
    ico_sizes = [16, 32, 48, 64, 128, 256]
    icons = [make_icon_at_size(s) for s in ico_sizes]
    ico_path = os.path.join(OUT_DIR, "icon.ico")
    icons[0].save(
        ico_path,
        format="ICO",
        sizes=[(s, s) for s in ico_sizes],
        append_images=icons[1:],
    )
    print(f"ICO saved: {ico_path}")
