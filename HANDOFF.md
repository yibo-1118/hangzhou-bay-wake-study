# HANDOFF — 新对话快速接手指南

> 最后更新：2026-05-27
> 当前进度：步骤10完成，准备步骤11（尾流分解）

---

## 项目概要

**杭州湾风电场集群尾流影响与偏航协同控制研究**，用 PyWake 2.6.20（环境名 `wakeflow_01`，路径 `D:\Download\conda\envs\wakeflow_01`）。

核心思路：从单场验证 → 集群S0(已建) → S1(已建+在建) → S2(偏航优化)，做"场内vs场间尾流分解"和"集群协同偏航控制"的对比研究。参考论文：Tan et al. (2024)。

详细路线见 `研究路线.md`、`分步操作指南.md`。

---

## 已完成：步骤0-6（数据地基+嵊泗2号单场验证）

### 步骤1-2：数据整理

- **14风场** WGS84 → UTM 51N 统一坐标 → `data/processed/unified_utm/*_UTM51N.csv`（513台风机）
- 上海临港二期(55台)拆分为临港1期(25)+临港2期(28)+临港边缘(2)，作为独立风场处理
- 机型-风场对应 → `data/processed/WT_tbl/farm_turbine_map.json`（14风场，全部确认）
- 数据来源：`data/processed/WT_tbl/最终风机类型.xlsx`（含逐台机型分配和功率/Ct曲线）
- 脚本：`src/core/decode_wt_tbl.py`、`src/core/coordinate_transform.py`

### 步骤3：机型库（核心模块）

`src/core/turbine_library.py` — 全局 `TURBINE_REGISTRY` dict，**12种机型**（11种PowerCtTabular + 1种CubePowerSimpleCt）：

| 机型 | 额定 | 直径 | 轮毂 | 数据类型 | 涉及风场 |
|------|:---:|:---:|:---:|------|------|
| WD-SWT-6.25-172 | 6.25MW | 172m | 110m | PowerCtTabular | 嵊泗2号#1-36 |
| MySE6.45-180 | 6.45MW | 178m | 111m | PowerCtTabular | 嵊泗2号#37-63 |
| SWT-4.0-146 | 4.0MW | 146m | 90m | PowerCtTabular | 嘉兴1号、岱山4号、临港1期 |
| XE148-4000 | 4.0MW | 150m | 96m | PowerCtTabular | 嘉兴1号#37-74 |
| H171-6.2MW | 6.2MW | 171m | 105m | PowerCtTabular | 嘉兴1号#31-32、临港边缘 |
| H220-8.35MW | 8.35MW | 220m | 130m | PowerCtTabular | 金山1号、岱山1号 |
| H176-6.25MW | 6.25MW | 176m | 105m | PowerCtTabular | 奉贤1期、嵊泗5&6 |
| SWT-6.0-110-172 | 6.0MW | 172m | 110m | PowerCtTabular | 嘉兴2号（数据同H176-6.25MW） |
| H-5.0-97-151 | 5.0MW | 151m | 97m | PowerCtTabular | 东海大桥2期#1-16,18-29 |
| MYSE-3.0-85-125 | 3.0MW | 85m | 125m | PowerCtTabular | 东海大桥1期 |
| MYSE-6.5-112-178 | 6.5MW | 178m | 112m | PowerCtTabular | 东海大桥扩容、东海大桥2期#17 |
| **W3600-122-90** | 3.6MW | 122m | 90m | **CubePowerSimpleCt** | 临港2期（无实测数据） |

**所有功率/Ct数据来自** `data/processed/WT_tbl/最终风机类型.xlsx`，Pchip插值到标准WS=3.0~25.0m/s(步长0.5)。

### 步骤4：风资源

从嵊泗2号LiDAR（70m, 15min）构建 `wind_freq_72x23.csv`（72风向×23风速联合频率矩阵，总和=1）。Weibull: A=7.74, k=2.49。

脚本：`src/core/build_wind_resource.py`

### 步骤5：嵊泗2号单场AEP

脚本：`src/shengsi2/aep.py`

**关键决策：** PyWake 2.6.20内置 `aep()` 在当前参数配置下概率归一化有bug（返回14 Wh vs 期望~15 GWh），采用**显式扫参+手动加权**——876个非零风况逐一调用 `wfm(x, y, wd, ws)`，用实测风频矩阵手动加权。

结果：AEP = **1,135.95 GWh**（vs SCADA 1,358.7 GWh = 83.6%），尾流效率 86.8%。

### 步骤6：SCADA验证

脚本：`src/shengsi2/scada_validate.py`

4台代表性风机（#1前缘/#11中场/#37后方/#63末端），398个分层采样点。LiDAR提供自由来流，SCADA Patv提供实测功率。

| 指标 | 数值 | 
|------|:---:|
| CC | 0.788 |
| NMAE | 22.7% |
| NRMSE | 39.9% |
| Bias | +9.1% |

NRMSE偏高但可解释（单点70m LiDAR代表18km×10km全场、未作风切变修正、默认k值）。CC证明模型物理趋势正确。论文做相对比较（S0/S1/S2），不受绝对偏差影响。

### 尝试过但回退的改进

风切变修正（α=0.0916, 嘉兴1号数据）→ 反而让Bias从+9.1%升到+11.7% → 已回退。结论：α值不通用，需用嵊泗2号自身数据标定。

---

## 关键技术决策速查

| 决策 | 方案 | 原因 |
|------|------|------|
| AEP怎么算 | 显式扫参+手动加权 | PyWake内置aep() bug |
| 权重来源 | 实测2D直方图 | 保留风速-风向相关性 |
| WD Ct不规则点 | Pchip插值 | 人工选点，风速不规则 |
| 为什么不用SCADA风速作来流 | — | 机舱风速计已受尾流影响 |
| 风切变修正 | 暂不应用 | 嘉兴1号的α不适用于嵊泗2号 |

---

## 数据位置速查

| 需要什么 | 路径 |
|------|------|
| 14风场UTM坐标 | `data/processed/unified_utm/*_UTM51N.csv` |
| 机型-风场映射 | `data/processed/WT_tbl/farm_turbine_map.json` |
| 机型库代码 | `src/core/turbine_library.py` |
| 风机类型+功率曲线 | `data/processed/WT_tbl/最终风机类型.xlsx` |
| 风频矩阵 | `data/processed/wind_resource/wind_freq_72x23.csv` |
| Weibull参数 | `data/processed/wind_resource/weibull_params.json` |
| 嵊泗2号LiDAR原始 | `data/raw/chengsierhao_data/测风塔数据/` |
| 嵊泗2号SCADA原始 | `data/raw/chengsierhao_data/aepdata/WTBDATA_EXCEL_2022/` |
| 嘉兴1号全部数据 | `data/raw/嘉兴一号/` |
| 嵊泗2号全部结果 | `results/shengsi2/` |

---

## 代码架构

```
src/
├── core/                          ← 共用基础 (步骤1-4)
│   ├── turbine_library.py         ← ★ 核心：12种机型
│   ├── coordinate_transform.py    ← WGS84→UTM
│   ├── build_wind_resource.py     ← LiDAR→风频矩阵
│   └── decode_wt_tbl.py           ← GBK编码修复
├── shengsi2/                      ← 嵊泗2号单场 (步骤5-6, 已完成)
│   ├── aep.py                     ← 单场AEP
│   ├── scada_validate.py          ← SCADA验证
│   ├── validation_plots.py        ← 验证图表
│   └── rsv_sensitivity.py         ← RSW敏感性对比
├── jiaxing1/                      ← 嘉兴1号单场 (步骤8, 未来)
├── cluster_build/                 ← 集群组装+仿真 (步骤7-10, 未来)
├── cluster_analysis/              ← 尾流分解 (步骤11, 未来)
├── yaw_control/                   ← 偏航优化 (步骤12-13, 未来)
└── paper_figures/                 ← 论文图表 (步骤14, 未来)
    └── cluster_overview.py

results/
├── shengsi2/                      ← 嵊泗2号全部产出
│   ├── aep.json
│   ├── scada_validation.json
│   ├── rsv_comparison.json
│   └── figures/                   ← 7张验证图
├── jiaxing1/                      ← 未来
├── cluster_s0/                    ← 未来
├── cluster_s1/                    ← 未来
├── decomposition/                 ← 未来
├── yaw/                           ← 未来
└── figures/                       ← 论文终图
```

**核心调用链：**
```python
from src.core.turbine_library import TURBINE_REGISTRY  # 机型
from py_wake.literature.gaussian_models import Bastankhah_PorteAgel_2014  # 尾流模型
wfm = Bastankhah_PorteAgel_2014(site, wts, k=0.032455)
sim = wfm(x, y, wd=wd, ws=ws)
power = sim.Power.values.squeeze()  # 每台风机功率(W)
```

---

## 步骤7：集群S0组装 ✅ 已完成 (2026-05-26)

- 14风场513台全部加载，无坐标重叠（最近间距390m）
- 12种机型逐台分配，集群范围 69km×70km
- 单风况测试通过（wd=270°, ws=8.5m/s，总功率1119 MW）
- 脚本：`src/cluster_build/assemble_s0.py`
- 详情：`workflow/step7_集群S0组装.md`

## 步骤10：S0全风况AEP ✅ 已完成 (2026-05-27)

- 876个风况全扫参，集群AEP=**8,291.82 GWh**，尾流损失**13.8%**
- 嵊泗2号集群中 vs 单场：1,126.6 vs 1,165.3 GWh（场间额外损失3.3%）
- 脚本：`src/cluster_build/run_s0.py`，耗时134秒
- 详情：`workflow/step10_S0全风况AEP.md`

## 下一步：步骤11

**尾流分解（场内 vs 场间）**：对每个风场量化"场内尾流"和"场间尾流"各自贡献多少损失，识别加害-受害关系。

## 步骤8（准备）

**嘉兴1号单场AEP验证：**

1. 加载嘉兴1号UTM坐标（74台）和SCADA数据，按 `farm_turbine_map.json` 分配机型
2. 复用嵊泗2号风频矩阵或可研报告Weibull参数作为风资源
3. PyWake 跑嘉兴1号单场 AEP，对比 SCADA 实际年发电量汇总值

> 注意：嘉兴1号缺自由来流时间序列（无LiDAR），只做AEP层面的汇总对比。

---

## 给新对话的启动指令

新对话开始时，直接说：

> "读一下 HANDOFF.md，了解项目状态，然后我们从步骤8开始"

或更详细：

> "先读 HANDOFF.md 和 workflow/step7_集群S0组装.md。我需要继续做步骤8（嘉兴1号AEP验证）或直接进入步骤10（S0全风况仿真）。"
