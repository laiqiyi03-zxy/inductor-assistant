"""参数扫描与 Pareto 前沿（面积↓、Q↑、R_dc↓）。"""
from __future__ import annotations

from dataclasses import replace

from .core import DesignInput, DesignResult, estimate


def scan(target_h: float, base: DesignInput, tolerance: float = 0.10,
         turns_list=None, width_list=None, spacing_list=None, outer_list=None,
         limit: int = 200) -> list[DesignResult]:
    """扫描几何组合，保留电感量在 target ± tolerance 内的候选，按面积升序。"""
    turns_list = turns_list or [2, 3, 4, 5, 6, 7, 8, 10, 12]
    width_list = width_list or [0.2, 0.3, 0.5, 0.8, 1.0]
    spacing_list = spacing_list or [0.15, 0.2, 0.3, 0.5]
    outer_list = outer_list or [5, 8, 10, 12, 15, 20]
    out: list[DesignResult] = []
    for n in turns_list:
        for w in width_list:
            for s in spacing_list:
                for d in outer_list:
                    cand = replace(base, turns=float(n), width_mm=w,
                                   spacing_mm=s, outer_mm=float(d))
                    try:
                        r = estimate(cand)
                    except ValueError:
                        continue
                    if abs(r.inductance_h - target_h) / target_h <= tolerance:
                        out.append(r)
    out.sort(key=lambda r: (r.area_mm2, -r.q_factor))
    return out[:limit]


def pareto_front(results: list[DesignResult]) -> list[DesignResult]:
    """非支配集：面积越小、Q 越大、R_dc 越小越好。"""
    front: list[DesignResult] = []
    for r in results:
        dominated = any(
            o is not r
            and o.area_mm2 <= r.area_mm2 and o.q_factor >= r.q_factor
            and o.r_dc_ohm <= r.r_dc_ohm
            and (o.area_mm2 < r.area_mm2 or o.q_factor > r.q_factor
                 or o.r_dc_ohm < r.r_dc_ohm)
            for o in results)
        if not dominated:
            front.append(r)
    return front
