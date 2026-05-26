# HANDOFF — 新对话快速接手指南

> 最后更新：2026-05-26
> 当前进度：步骤6完成，准备步骤7（嘉兴1号AEP验证）

---

## 项目概要

**杭州湾风电场集群尾流影响与偏航协同控制研究**，用 PyWake 2.6.20（环境名 `wakeflow_01`，路径 `D:\Download\conda\envs\wakeflow_01`）。

核心思路：从单场验证 → 集群S0(已建) → S1(已建+在建) → S2(偏航优化)，做"场内vs场间尾流分解"和"集群协同偏航控制"的对比研究。参考论文：Tan et al. (2024)。

详细路线见 `研究路线.md`、`分步操作指南.md`。

---

## 已完成：步骤0-6（数据地基+嵊泗2号单场验证）

### 步骤1-2：数据整理

- 12风场WGS84 → UTM 51N 统一坐标 → `data/processed/unified_utm/*_UTM51N.csv`（513台风机）
- 机型-风场对应 → `data/processed/WT_tbl/farm_turbine_map.json`（2个confirmed + 7个inferred + 3个uncertain）
- 脚本：`src/utils/decode_wt_tbl.py`、`src/utils/coordinate_transform.py`

### 步骤3：机型库（核心模块）

`src/utils/turbine_library.py` — 全局 `TURBINE_REGISTRY` dict，14种机型：

| 等级 | 数量 | 机型 | PowerCt类型 |
|:---:|:---:|------|:---:|
| A | 4 | XE148-4000, SWT-4.0-146, WD-SWT-6.25-172, MySE6.45-180 | PowerCtTabular（实测功率+Ct） |
| B | 2 | DF-7MW, H171-6.2MW | CubePowerSimpleCt（有功率缺Ct） |
| C | 8 | GWH230-8.5MW等 | CubePowerSimpleCt（全自动） |

**关键API约束：** PyWake 2.6的 `PowerCtTabular(ws, power, 'kW', ct)` 中 `ct` 是必传参数，无法"只传功率不传Ct"。WD和MySE的Ct从技术手册PDF曲线图人工选点 + Pchip插值获得。

### 步骤4：风资源

从嵊泗2号LiDAR（70m, 15min）构建 `wind_freq_72x23.csv`（72风向×23风速联合频率矩阵，总和=1）。Weibull: A=7.74, k=2.49。

脚本：`src/utils/build_wind_resource.py`

### 步骤5：嵊泗2号单场AEP

脚本：`src/validation/validate_shengsi2.py`

**关键决策：** PyWake 2.6.20内置 `aep()` 在当前参数配置下概率归一化有bug（返回14 Wh vs 期望~15 GWh），采用**显式扫参+手动加权**——876个非零风况逐一调用 `wfm(x, y, wd, ws)`，用实测风频矩阵手动加权。

结果：AEP = **1,135.95 GWh**（vs SCADA 1,358.7 GWh = 83.6%），尾流效率 86.8%。

### 步骤6：SCADA验证

脚本：`src/validation/validate_with_scada.py`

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
| 12风场UTM坐标 | `data/processed/unified_utm/*_UTM51N.csv` |
| 机型-风场映射 | `data/processed/WT_tbl/farm_turbine_map.json` |
| 机型库代码 | `src/utils/turbine_library.py` |
| 风频矩阵 | `data/processed/wind_resource/wind_freq_72x23.csv` |
| Weibull参数 | `data/processed/wind_resource/weibull_params.json` |
| 嵊泗2号LiDAR原始 | `data/raw/chengsierhao_data/测风塔数据/` |
| 嵊泗2号SCADA原始 | `data/raw/chengsierhao_data/aepdata/WTBDATA_EXCEL_2022/` |
| 嘉兴1号全部数据 | `data/raw/嘉兴一号/` |
| 风机类型Excel | `data/processed/WT_tbl/风机类型.xlsx` |
| AEP结果 | `results/tables/shengsi2_aep.json` |
| 验证结果 | `results/tables/scada_validation.json` |
| 验证图表 | `results/figures/` |

---

## 代码架构

```
src/
├── utils/
│   ├── turbine_library.py        ← ★ 核心：14种机型，所有仿真脚本import它
│   ├── coordinate_transform.py   ← WGS84→UTM
│   ├── build_wind_resource.py    ← LiDAR→风频矩阵
│   ├── decode_wt_tbl.py          ← GBK编码修复
│   └── plot_cluster_overview.py  ← 集群布局图
└── validation/
    ├── validate_shengsi2.py      ← 步骤5：单场AEP
    ├── validate_with_scada.py    ← 步骤6：SCADA验证
    ├── plot_validation_figures.py ← 步骤6：验证图表
    └── compare_rsv_rotor_avg.py  ← RSW敏感性对比
```

**核心调用链：**
```python
from src.utils.turbine_library import TURBINE_REGISTRY  # 机型
from py_wake.literature.gaussian_models import Bastankhah_PorteAgel_2014  # 尾流模型
wfm = Bastankhah_PorteAgel_2014(site, wts, k=0.032455)
sim = wfm(x, y, wd=wd, ws=ws)
power = sim.Power.values.squeeze()  # 每台风机功率(W)
```

---

## 下一步：步骤7

**嘉兴1号单场AEP验证：**

1. 加载嘉兴1号UTM坐标（74台，缺75号风机坐标）和SCADA数据
2. 按 `farm_turbine_map.json` 为每台风机分配机型（4种机型混合：SWT-4.0-146、H171-6.2MW、XE148-4000、DF-7MW）
3. 用可研报告的风资源参数（Weibull/风频）作为风资源输入
4. PyWake 跑嘉兴1号单场 AEP，对比 SCADA 实际年发电量（汇总值）
5. 验证4种等级A/B机型组成的混合风场能给出合理结果

> 注意：嘉兴1号缺自由来流时间序列（无LiDAR），只做AEP层面的汇总对比，不做逐风况NMAE。

## 步骤8（准备）

**组装12风场完整集群布局S0：**

1. 加载12个 `*_UTM51N.csv`，拼接为统一的 `(x_all, y_all)` 数组
2. 根据 `farm_turbine_map.json` 为每台风机分配机型
3. 处理3个uncertain风场（上海临港二期55台、嘉兴2号50台、岱山1号36台）的机型——暂时用合理假设或向导师确认
4. 验证集群布局无坐标重叠

**阻塞项：** 3个uncertain风场的机型待确认。

---

## 给新对话的启动指令

新对话开始时，直接说：

> "读一下 HANDOFF.md，了解项目状态，然后我们从步骤7（嘉兴1号AEP验证）开始"

或更详细：

> "先读 HANDOFF.md 和 workflow/阶段总结_数据地基与单场验证.md，我需要继续做步骤7：嘉兴1号单场AEP验证。步骤8是组装12风场集群S0（阻塞项：3个风场机型待确认）。"
