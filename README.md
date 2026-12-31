# 平面螺旋电感与磁性薄膜电感设计助手

#嘉立创EDA AI生态热身赛

面向板级/片上平面螺旋电感的快速估算工具：给定几何与工作条件，
用经典闭式公式估算电感量、电阻、Q 值与磁性薄膜饱和裕量，
支持参数扫描选型、螺旋 SVG 生成、Markdown 设计报告，
并可只读解析嘉立创 EDA 专业版 `.eprj3` 文件夹工程的结构。

纯 Python 3 标准库，零第三方依赖，零成本运行。

## 快速开始

```bash
# 单点计算（方形螺旋 N=5，外径 10mm，线宽 0.5mm，间距 0.3mm，1MHz）
python3 -m inductor_assistant calc

# 圆形螺旋 + 磁性薄膜参数
python3 -m inductor_assistant calc --shape circular --turns 8 --outer-mm 12 \
  --width-mm 0.4 --spacing-mm 0.2 --freq-hz 10000000 \
  --film-mu-r 500 --film-bs-t 1.0 --film-thickness-um 2

# 参数扫描：找 1uH ±10% 的候选（* 为 Pareto 前沿：面积/Q/电阻权衡）
python3 -m inductor_assistant scan --target-uh 1.0

# 生成螺旋 SVG（可作 EDA 导入参考）与 Markdown 设计报告
python3 -m inductor_assistant svg -o spiral.svg
python3 -m inductor_assistant report -o report.md

# 只读解析 .eprj3 工程结构（目录或索引文件均可）
python3 -m inductor_assistant eprj3 /path/to/MyProject
```

## 测试（3 个可运行案例）

```bash
python3 -m unittest discover -s tests -v
```

- 案例 1：方形螺旋基准算例，Mohan 电流片公式与修正 Wheeler 公式互校；
- 案例 2：圆形螺旋计算 + 1uH 参数扫描与 Pareto 前沿；
- 案例 3：磁性薄膜增强/饱和粗估 + SVG/报告生成 + `.eprj3` 记录解析。

## 公式出处与适用范围

- 电感量：S. S. Mohan, M. del Mar Hershenson, S. P. Boyd, T. H. Lee,
  "Simple Accurate Expressions for Planar Spiral Inductances",
  IEEE Journal of Solid-State Circuits, 34(10), 1419–1424, 1999。
  采用其中的电流片（current-sheet）表达式为主结果、修正 Wheeler
  表达式交叉校验，形状系数（方形/圆形）均出自该文表格。
  适用：单层空心平面螺旋，填充比约 0.1–0.9，典型精度数个百分点。
- 趋肤深度 δ = √(ρ/(πfμ₀))，交流电阻为一阶趋肤近似，未计邻近效应。
- Q 值仅计导体损耗，未计介质损耗、辐射与自谐振。
- 磁性薄膜电感增强与饱和裕量为一阶耦合/磁通粗估模型，
  只表达量级趋势，**不是电磁仿真**；定版前须 FEM 或实测验证。

## .eprj3 接入状态（诚实说明）

依据公开格式资料（easyeda/easyeda-viewer 的 eprj3-intro.md 及官方
easyeda-pro-file-format 规范说明），`.eprj3` 为文件夹化工程：
根目录含索引文件与 `sch/`、`pcb/`、`panel/` 子目录，源码为逐行
JSON 记录。本工具已实现**只读结构解析**（列文档、统计记录类型、
提取 DOCHEAD/META）。尚未用真实样例工程联调，写入/回写未实现；
待提供样例工程后联调并扩展，不以假数据冒充接入。

## 目标验收表

| 目标 | 状态 |
|---|---|
| 方形/圆形螺旋电感量估算（双公式互校） | ✅ 已实现，测试通过 |
| R_dc / 趋肤 R_ac / Q / 电流密度 | ✅ 已实现 |
| 磁性薄膜增强与饱和裕量粗估（假设明示） | ✅ 已实现 |
| 参数扫描 + Pareto 前沿 | ✅ 已实现 |
| 螺旋 SVG 生成（含尺寸标注） | ✅ 已实现 |
| Markdown 设计报告 | ✅ 已实现 |
| .eprj3 只读结构解析 | ✅ 已实现（待真实样例联调） |
| .eprj3 回写 / lceda-pro CLI 适配 / MCP 接口 | ⏳ 后续迭代 |
| DXF 几何导出 | ⏳ 后续迭代 |

## 局限性

近似模型而非仿真；不处理多层螺旋、磁芯完整磁路、自谐振与
温度漂移。所有结果仅供设计前快速选型与量级判断。

## 许可证

MIT，见 LICENSE。
