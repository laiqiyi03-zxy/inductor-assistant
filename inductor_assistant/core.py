"""平面螺旋电感计算引擎（近似模型）。

公式出处：
- Mohan, Hershenson, Boyd, Lee, "Simple Accurate Expressions for Planar
  Spiral Inductances", IEEE J. Solid-State Circuits, 34(10), 1419-1424, 1999.
  电流片（current-sheet）表达式与修正 Wheeler 表达式及形状系数均出自该文。
- 趋肤深度 delta = sqrt(rho / (pi f mu0)) 为经典电磁学结果。

适用范围：单层平面螺旋、空心（无磁芯）基准；填充比 rho 约 0.1-0.9。
磁性薄膜/磁芯的影响用一阶耦合模型粗估（见 estimate 的假设说明），
不是电磁仿真，不能替代实测或 FEM 验证。
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

MU0 = 4.0 * math.pi * 1e-7          # H/m
RHO_CU = 1.724e-8                   # ohm·m, 铜 20°C

# Mohan et al. 1999 表 I（修正 Wheeler K1/K2）与表 II（电流片 c1..c4）
COEFFS = {
    "square":   {"K1": 2.34, "K2": 2.75, "c": (1.27, 2.07, 0.18, 0.13), "perim": 4.0},
    "circular": {"K1": None, "K2": None, "c": (1.00, 2.46, 0.00, 0.20), "perim": math.pi},
}


@dataclass
class DesignInput:
    shape: str = "square"          # square | circular
    turns: float = 5.0             # 匝数 N（可为半匝）
    outer_mm: float = 10.0         # 外径/外边长 d_out
    width_mm: float = 0.5          # 线宽 w
    spacing_mm: float = 0.3        # 匝间距 s
    copper_um: float = 35.0        # 铜厚 t（1 oz ≈ 35 um）
    freq_hz: float = 1e6           # 工作频率
    current_a: float = 1.0         # 工作电流（峰值）
    # 磁性薄膜/磁芯（可选，None 表示空心）
    film_mu_r: float | None = None     # 相对磁导率
    film_bs_t: float | None = None     # 饱和磁密 Bs (T)
    film_thickness_um: float | None = None
    film_coupling: float = 0.3         # 耦合系数 eta ∈ [0,1]，一阶模型参数

    def validate(self) -> None:
        if self.shape not in COEFFS:
            raise ValueError(f"shape 必须是 {list(COEFFS)} 之一")
        for name in ("turns", "outer_mm", "width_mm", "copper_um", "freq_hz"):
            if getattr(self, name) <= 0:
                raise ValueError(f"{name} 必须为正数")
        if self.spacing_mm < 0 or self.current_a < 0:
            raise ValueError("spacing_mm / current_a 不能为负")
        if not 0.0 <= self.film_coupling <= 1.0:
            raise ValueError("film_coupling 必须在 [0, 1] 内")
        if self.inner_mm <= 0:
            raise ValueError(
                f"几何不成立：内径 {self.inner_mm:.3f} mm ≤ 0，"
                "请减小匝数/线宽/间距或增大外径")

    @property
    def inner_mm(self) -> float:
        n = self.turns
        return self.outer_mm - 2 * n * self.width_mm - 2 * max(n - 1, 0) * self.spacing_mm


@dataclass
class DesignResult:
    inp: DesignInput
    inner_mm: float
    avg_mm: float
    fill_ratio: float
    inductance_h: float                 # 电流片公式（主结果，空心）
    inductance_wheeler_h: float | None  # 修正 Wheeler（交叉校验，圆形无系数）
    trace_length_m: float
    r_dc_ohm: float
    skin_depth_m: float
    r_ac_ohm: float
    q_factor: float
    current_density_a_mm2: float
    area_mm2: float
    # 磁性薄膜粗估（无薄膜参数时为 None）
    inductance_film_h: float | None = None
    b_peak_t: float | None = None
    saturation_margin: float | None = None   # Bs / B_peak，>1 表示未饱和（粗估）
    warnings: list[str] = field(default_factory=list)


def estimate(inp: DesignInput) -> DesignResult:
    inp.validate()
    co = COEFFS[inp.shape]
    d_out = inp.outer_mm * 1e-3
    d_in = inp.inner_mm * 1e-3
    d_avg = (d_out + d_in) / 2.0
    rho_fill = (d_out - d_in) / (d_out + d_in)
    n = inp.turns

    c1, c2, c3, c4 = co["c"]
    L = MU0 * n**2 * d_avg * c1 / 2.0 * (math.log(c2 / rho_fill) + c3 * rho_fill + c4 * rho_fill**2)
    L_w = None
    if co["K1"] is not None:
        L_w = co["K1"] * MU0 * n**2 * d_avg / (1.0 + co["K2"] * rho_fill)

    length = co["perim"] * d_avg * n
    w = inp.width_mm * 1e-3
    t = inp.copper_um * 1e-6
    r_dc = RHO_CU * length / (w * t)
    delta = math.sqrt(RHO_CU / (math.pi * inp.freq_hz * MU0))
    t_eff = delta * (1.0 - math.exp(-t / delta))   # 一阶趋肤近似，未计邻近效应
    r_ac = RHO_CU * length / (w * t_eff)
    q = 2.0 * math.pi * inp.freq_hz * L / r_ac
    j = inp.current_a / (inp.width_mm * inp.copper_um * 1e-3)  # A/mm^2
    area = inp.outer_mm**2 if inp.shape == "square" else math.pi * inp.outer_mm**2 / 4.0

    warnings: list[str] = []
    if not 0.1 <= rho_fill <= 0.9:
        warnings.append(f"填充比 {rho_fill:.2f} 超出公式常用范围 0.1–0.9，结果仅供参考")
    if inp.width_mm > 0 and inp.spacing_mm / inp.width_mm > 3:
        warnings.append("间距/线宽 > 3，超出 Mohan 公式典型拟合范围")
    if L_w is not None and abs(L_w - L) / L > 0.15:
        warnings.append("电流片与修正 Wheeler 两式相差 >15%，几何可能处于公式边缘区")

    L_film = b_peak = margin = None
    if inp.film_mu_r is not None:
        # 一阶模型：L_film ≈ L_air * (1 + eta*(mu_r-1)*t_f/(t_f + w))
        # eta 为用户给定的耦合系数；该式只表达量级趋势，非解析解。
        t_f = (inp.film_thickness_um or 1.0) * 1e-6
        factor = 1.0 + inp.film_coupling * (inp.film_mu_r - 1.0) * t_f / (t_f + w)
        L_film = L * factor
        warnings.append("磁性薄膜电感量为一阶耦合模型粗估，须以实测/FEM 为准")
        if inp.film_bs_t is not None:
            # 磁通粗估：Phi = L_film*I/N，薄膜有效截面 A_e ≈ t_f * d_avg，
            # B ≈ Phi/A_e。A_e 取法是量级假设，实际磁通分布须 FEM/实测。
            a_e = t_f * d_avg
            b_peak = L_film * inp.current_a / (n * a_e)
            margin = inp.film_bs_t / b_peak if b_peak > 0 else float("inf")
            if margin < 1.5:
                warnings.append(f"饱和裕量粗估仅 {margin:.2f}，接近饱和区，需复核")

    return DesignResult(
        inp=inp, inner_mm=inp.inner_mm, avg_mm=d_avg * 1e3, fill_ratio=rho_fill,
        inductance_h=L, inductance_wheeler_h=L_w, trace_length_m=length,
        r_dc_ohm=r_dc, skin_depth_m=delta, r_ac_ohm=r_ac, q_factor=q,
        current_density_a_mm2=j, area_mm2=area,
        inductance_film_h=L_film, b_peak_t=b_peak, saturation_margin=margin,
        warnings=warnings)


def fmt_l(h: float) -> str:
    if h >= 1e-3:
        return f"{h*1e3:.3f} mH"
    if h >= 1e-6:
        return f"{h*1e6:.3f} uH"
    return f"{h*1e9:.1f} nH"
