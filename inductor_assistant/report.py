"""Markdown 设计报告生成。"""
from __future__ import annotations

from .core import DesignResult, fmt_l


def markdown_report(r: DesignResult) -> str:
    i = r.inp
    lines = [
        "# 平面螺旋电感设计报告",
        "",
        "## 输入参数",
        "",
        f"- 形状：{'方形' if i.shape == 'square' else '圆形'}螺旋，匝数 N = {i.turns:g}",
        f"- 外径 d_out = {i.outer_mm:g} mm，内径 d_in = {r.inner_mm:.2f} mm，"
        f"平均径 d_avg = {r.avg_mm:.2f} mm，填充比 = {r.fill_ratio:.3f}",
        f"- 线宽 w = {i.width_mm:g} mm，间距 s = {i.spacing_mm:g} mm，铜厚 t = {i.copper_um:g} um",
        f"- 工作频率 f = {i.freq_hz:g} Hz，工作电流 I = {i.current_a:g} A",
    ]
    if i.film_mu_r is not None:
        lines.append(f"- 磁性薄膜：mu_r = {i.film_mu_r:g}，Bs = {i.film_bs_t} T，"
                     f"厚度 = {i.film_thickness_um} um，耦合系数 eta = {i.film_coupling:g}")
    lines += [
        "",
        "## 估算结果（近似模型）",
        "",
        f"- 电感量（Mohan 电流片公式，空心）：**{fmt_l(r.inductance_h)}**",
    ]
    if r.inductance_wheeler_h is not None:
        lines.append(f"- 电感量（修正 Wheeler 交叉校验）：{fmt_l(r.inductance_wheeler_h)}")
    if r.inductance_film_h is not None:
        lines.append(f"- 电感量（含磁性薄膜一阶粗估）：{fmt_l(r.inductance_film_h)}")
    lines += [
        f"- 走线总长 ≈ {r.trace_length_m*1e3:.1f} mm，占用面积 ≈ {r.area_mm2:.1f} mm²",
        f"- 直流电阻 R_dc ≈ {r.r_dc_ohm*1e3:.2f} mΩ",
        f"- 趋肤深度 delta ≈ {r.skin_depth_m*1e6:.1f} um，交流电阻 R_ac ≈ {r.r_ac_ohm*1e3:.2f} mΩ"
        "（未计邻近效应，实际偏大）",
        f"- Q 值一阶估算 ≈ {r.q_factor:.1f}（仅计导体损耗，未计介质/辐射/磁芯损耗）",
        f"- 电流密度 J ≈ {r.current_density_a_mm2:.1f} A/mm²",
    ]
    if r.b_peak_t is not None:
        lines.append(f"- 峰值磁密粗估 B ≈ {r.b_peak_t:.3f} T，饱和裕量 Bs/B ≈ {r.saturation_margin:.2f}")
    if r.warnings:
        lines += ["", "## 警告", ""] + [f"- {w}" for w in r.warnings]
    lines += [
        "",
        "## 模型假设与局限性",
        "",
        "- 电感量：Mohan et al., IEEE JSSC 34(10), 1999 电流片/修正 Wheeler 闭式公式，"
        "单层空心平面螺旋，典型精度数个百分点；基板、邻近金属、引出线会带来偏差。",
        "- R_ac 只计趋肤效应一阶近似，未计邻近效应；Q 未计介质损耗与自谐振，"
        "频率接近自谐振频率时完全失效。",
        "- 磁性薄膜增强与饱和裕量为一阶耦合/磁路粗估，只表达量级趋势，"
        "设计定版前必须用 FEM 仿真或实测验证。",
        "",
        "#嘉立创EDA AI生态热身赛",
        "",
    ]
    return "\n".join(lines)
