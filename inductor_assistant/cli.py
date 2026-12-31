"""命令行入口：calc / scan / svg / report / eprj3 五个子命令。"""
from __future__ import annotations

import argparse
import json
import sys

from .core import DesignInput, estimate, fmt_l
from .eprj3 import inspect_project
from .geometry import spiral_svg
from .report import markdown_report
from .scan import pareto_front, scan


def _add_common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--shape", choices=["square", "circular"], default="square")
    p.add_argument("--turns", type=float, default=5)
    p.add_argument("--outer-mm", type=float, default=10)
    p.add_argument("--width-mm", type=float, default=0.5)
    p.add_argument("--spacing-mm", type=float, default=0.3)
    p.add_argument("--copper-um", type=float, default=35)
    p.add_argument("--freq-hz", type=float, default=1e6)
    p.add_argument("--current-a", type=float, default=1.0)
    p.add_argument("--film-mu-r", type=float, default=None)
    p.add_argument("--film-bs-t", type=float, default=None)
    p.add_argument("--film-thickness-um", type=float, default=None)
    p.add_argument("--film-coupling", type=float, default=0.3)


def _input(a) -> DesignInput:
    return DesignInput(shape=a.shape, turns=a.turns, outer_mm=a.outer_mm,
                       width_mm=a.width_mm, spacing_mm=a.spacing_mm,
                       copper_um=a.copper_um, freq_hz=a.freq_hz,
                       current_a=a.current_a, film_mu_r=a.film_mu_r,
                       film_bs_t=a.film_bs_t,
                       film_thickness_um=a.film_thickness_um,
                       film_coupling=a.film_coupling)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="inductor-assistant",
                                 description="平面螺旋电感与磁性薄膜电感设计助手")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("calc", "svg", "report"):
        _add_common(sub.add_parser(name))
    sub.choices["svg"].add_argument("-o", "--output", default="spiral.svg")
    sub.choices["report"].add_argument("-o", "--output", default=None)
    sp = sub.add_parser("scan")
    _add_common(sp)
    sp.add_argument("--target-uh", type=float, required=True)
    sp.add_argument("--tolerance", type=float, default=0.10)
    ep = sub.add_parser("eprj3")
    ep.add_argument("path", help=".eprj3 工程目录或索引文件")
    a = ap.parse_args(argv)

    try:
        if a.cmd == "calc":
            r = estimate(_input(a))
            print(f"L = {fmt_l(r.inductance_h)}"
                  + (f"（Wheeler 校验 {fmt_l(r.inductance_wheeler_h)}）"
                     if r.inductance_wheeler_h else ""))
            if r.inductance_film_h:
                print(f"L（含磁性薄膜粗估）= {fmt_l(r.inductance_film_h)}，"
                      f"饱和裕量 ≈ {r.saturation_margin}")
            print(f"R_dc = {r.r_dc_ohm*1e3:.2f} mΩ，R_ac = {r.r_ac_ohm*1e3:.2f} mΩ，"
                  f"Q ≈ {r.q_factor:.1f}，J = {r.current_density_a_mm2:.1f} A/mm²，"
                  f"面积 = {r.area_mm2:.1f} mm²")
            for w in r.warnings:
                print(f"警告：{w}")
        elif a.cmd == "scan":
            results = scan(a.target_uh * 1e-6, _input(a), tolerance=a.tolerance)
            front = {id(r) for r in pareto_front(results)}
            print(f"目标 {a.target_uh} uH ±{a.tolerance:.0%}，候选 {len(results)} 个"
                  "（* 为 Pareto 前沿）")
            print(f"{'N':>4} {'w/mm':>5} {'s/mm':>5} {'d/mm':>5} {'L/uH':>8} "
                  f"{'Q':>6} {'Rdc/mΩ':>8} {'面积/mm²':>9}")
            for r in results[:30]:
                i = r.inp
                print(f"{'*' if id(r) in front else ' '}{i.turns:>3g} {i.width_mm:>5g} "
                      f"{i.spacing_mm:>5g} {i.outer_mm:>5g} {r.inductance_h*1e6:>8.3f} "
                      f"{r.q_factor:>6.1f} {r.r_dc_ohm*1e3:>8.2f} {r.area_mm2:>9.1f}")
        elif a.cmd == "svg":
            with open(a.output, "w", encoding="utf-8") as f:
                f.write(spiral_svg(_input(a)))
            print(f"已写入 {a.output}")
        elif a.cmd == "report":
            text = markdown_report(estimate(_input(a)))
            if a.output:
                with open(a.output, "w", encoding="utf-8") as f:
                    f.write(text)
                print(f"已写入 {a.output}")
            else:
                print(text)
        elif a.cmd == "eprj3":
            print(json.dumps(inspect_project(a.path), ensure_ascii=False, indent=2))
    except (ValueError, FileNotFoundError) as e:
        print(f"错误：{e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
