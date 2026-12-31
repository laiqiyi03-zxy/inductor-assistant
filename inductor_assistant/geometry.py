"""螺旋几何生成：SVG（中心线 + 线宽描边 + 尺寸标注），可作 EDA 导入参考。"""
from __future__ import annotations

import math

from .core import DesignInput


def _square_points(inp: DesignInput) -> list[tuple[float, float]]:
    """方形螺旋中心线（mm，原点为中心）。"""
    pitch = inp.width_mm + inp.spacing_mm
    half = inp.outer_mm / 2.0 - inp.width_mm / 2.0
    pts: list[tuple[float, float]] = []
    x, y = -half, -half
    pts.append((x, y))
    # 方向序列：右、上、左、下，每两步边长减一个 pitch
    dirs = [(1, 0), (0, 1), (-1, 0), (0, -1)]
    side = 2 * half
    steps = int(inp.turns * 4)
    for i in range(steps):
        dx, dy = dirs[i % 4]
        length = side - (i // 2) * pitch if i >= 2 else side
        if length <= 0:
            break
        x, y = x + dx * length, y + dy * length
        pts.append((x, y))
    return pts


def _circular_points(inp: DesignInput) -> list[tuple[float, float]]:
    """圆形阿基米德螺旋中心线（mm）。"""
    r_out = inp.outer_mm / 2.0 - inp.width_mm / 2.0
    pitch = inp.width_mm + inp.spacing_mm
    total = inp.turns * 2 * math.pi
    pts = []
    steps = max(int(inp.turns * 72), 72)
    for i in range(steps + 1):
        theta = total * i / steps
        r = r_out - pitch * theta / (2 * math.pi)
        if r < 0:
            break
        pts.append((r * math.cos(theta), r * math.sin(theta)))
    return pts


def spiral_svg(inp: DesignInput, scale: float = 20.0) -> str:
    """scale: px per mm。返回完整 SVG 文本。"""
    inp.validate()
    pts = _square_points(inp) if inp.shape == "square" else _circular_points(inp)
    size = inp.outer_mm * scale
    margin = 30
    cx = cy = size / 2 + margin
    poly = " ".join(f"{cx + x*scale:.1f},{cy - y*scale:.1f}" for x, y in pts)
    w_px = inp.width_mm * scale
    dim_y = cy + size / 2 + 18
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{size + 2*margin:.0f}" height="{size + 2*margin + 24:.0f}" viewBox="0 0 {size + 2*margin:.0f} {size + 2*margin + 24:.0f}">
  <rect width="100%" height="100%" fill="white"/>
  <polyline points="{poly}" fill="none" stroke="#b87333" stroke-width="{w_px:.1f}" stroke-linejoin="miter"/>
  <line x1="{cx - size/2:.1f}" y1="{dim_y:.1f}" x2="{cx + size/2:.1f}" y2="{dim_y:.1f}" stroke="black" stroke-width="1"/>
  <text x="{cx:.1f}" y="{dim_y + 16:.1f}" font-size="12" text-anchor="middle">d_out = {inp.outer_mm:g} mm, N = {inp.turns:g}, w = {inp.width_mm:g} mm, s = {inp.spacing_mm:g} mm</text>
</svg>
'''
