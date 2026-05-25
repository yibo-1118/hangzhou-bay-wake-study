# 步骤3：机型库搭建 — 补齐功率曲线和Ct曲线

> 完成时间：2026-05-18（更新于同日）
> 环境：wakeflow_01 (PyWake 2.6.20)
> 核心文件：`src/utils/turbine_library.py`

---

## 一、目标

为研究区域内全部14种风电机型创建 PyWake 可用的 `WindTurbine` 对象，使后续尾流仿真可以直接调用。

## 二、PyWake 核心概念

### 2.1 WindTurbine 对象

PyWake 中，一台风机由 `WindTurbine` 类表示，构造参数为：

```python
WindTurbine(
    name='机型名称',          # str, 标识
    diameter=149.6,          # float, 风轮直径 (m)
    hub_height=96.2,         # float, 轮毂高度 (m)
    powerCtFunction=...,     # PowerCtFunction, 定义功率和推力系数曲线
)
```

`WindTurbine` 对象提供两个关键方法，用于尾流计算：

```python
wt.power(ws)  # 输入风速(m/s), 返回输出功率(W)
wt.ct(ws)     # 输入风速(m/s), 返回推力系数(dimensionless)
```

PyWake 的尾流模型内部调用 `wt.ct(ws)` 获取推力系数来计算尾流亏损——这是尾流建模的核心输入。

### 2.2 PowerCtFunction — 功率/Ct曲线的载体

#### 方式一：PowerCtTabular — 查表法

```python
from py_wake.wind_turbines.power_ct_functions import PowerCtTabular

ws = np.arange(3.0, 25.5, 0.5)  # 45个风速点: 3, 3.5, 4, ..., 25 m/s
power = np.array([115.42, 198.12, ...])  # 45个功率值 (kW)
ct = np.array([1.18199, 1.04171, ...])   # 45个Ct值

PowerCtTabular(ws, power, 'kW', ct)
```

**工作原理：** 给定离散的 (风速, 功率, Ct) 三元组，内部使用 **PchipInterpolator**（保形三次Hermite插值）在数据点之间平滑插值。调用 `wt.power(8.3)` 时，在 8.0 和 8.5 的功率值之间插值返回。

**限制：** PyWake 2.6.20 中 `ct` 是**必传参数**，不允许只传功率不传Ct。这是本步骤的核心约束。

#### 方式二：CubePowerSimpleCt — 解析法

```python
from py_wake.wind_turbines.power_ct_functions import CubePowerSimpleCt

CubePowerSimpleCt(
    ws_cutin=3,          # 切入风速 (m/s)
    ws_cutout=25,        # 切出风速 (m/s)
    ws_rated=12,         # 额定风速 (m/s)
    power_rated=5000,    # 额定功率 (kW)
    power_unit='kW',
    # ct=0.8889,         # 运行段Ct (默认8/9 ≈ Betz极限)
)
```

**工作原理：**
- **功率曲线：** P = P_rated × ((V-V_cutin)/(V_rated-V_cutin))³（切入到额定之间）
- **Ct曲线：** 运行段恒定Ct=8/9，额定后二次多项式平滑过渡到0.03

---

## 三、数据分级与当前状态

### 等级A：功率+Ct实测（4种）— 使用 PowerCtTabular

数据来源：`风机类型.xlsx` 中各机型专用sheet，来自技术协议/技术手册。

| 机型 | 额定 | 直径 | 轮毂 | 数据来源sheet | 备注 |
|------|:---:|:---:|:---:|------|------|
| XE148-4000 | 4.0 MW | 149.6 m | 96.2 m | `XE148-4000（叶片直径149.6m）` | ρ=1.219版本 |
| SWT-4.0-146 | 4.0 MW | 146.0 m | 90.0 m | `SWT-4.0-146` | |
| WD-SWT-6.25-172 | 6.25 MW | 172.0 m | 110.0 m | `WD-SWT-6.25-172` | ⚠ Ct风速不规则, Pchip插值到标准网格 |
| MySE6.45-180 | 6.45 MW | 178.0 m | 111.0 m | `MySE6.45-180` | |

代码逻辑（以WD-SWT-6.25-172为例）：

```python
def _load_sheet_power_ct(sheet_name, ws_col, pwr_col, ct_col):
    """从Excel sheet提取功率+Ct, Pchip插值到标准WS网格"""
    import pandas as pd
    from scipy.interpolate import PchipInterpolator
    df = pd.read_excel('风机类型.xlsx', sheet_name=sheet_name)
    
    # 提取三列数值 (跳过表头混杂行)
    ws_raw = pd.to_numeric(df.iloc[:, ws_col], errors='coerce')
    power_raw = pd.to_numeric(df.iloc[:, pwr_col], errors='coerce')
    ct_raw = pd.to_numeric(df.iloc[:, ct_col], errors='coerce')
    data = pd.DataFrame({'ws': ws_raw, 'power': power_raw, 'ct': ct_raw}).dropna()
    
    # Pchip插值到标准WS网格 (3~25 m/s, 步长0.5)
    return (PchipInterpolator(data['ws'], data['power'])(WS),
            PchipInterpolator(data['ws'], data['ct'])(WS))

# WD的Ct风速是不规则点(从Ct曲线图上人工选取), Pchip自动处理
power, ct = _load_sheet_power_ct('WD-SWT-6.25-172', ws_col=4, pwr_col=5, ct_col=8)
wt = WindTurbine(name='WD-SWT-6.25-172', diameter=172.0, hub_height=110.0,
                 powerCtFunction=PowerCtTabular(WS, power, 'kW', ct))
```

**WD的Ct处理细节：**
WD-SWT-6.25-172的Ct数据是从技术手册的Ct曲线图上人工选取的点，风速值不规则（如3.02, 3.57, 4.01...而非3.0, 3.5, 4.0）。`PchipInterpolator`将不规则点插值到标准的45点WS网格（3, 3.5, 4, ..., 25）。Pchip（保形三次Hermite）的优点是不会像三次样条那样在数据稀疏处产生过冲。

### 等级B：有功率、缺Ct（2种）— 使用 CubePowerSimpleCt

| 机型 | 额定 | 直径 | 轮毂 | 功率数据来源 | Ct状态 |
|------|:---:|:---:|:---:|------|:---:|
| DF-7MW | 7.0 MW | 186.0 m | 98.0 m | 技术协议 | ❌ Excel中无Ct |
| H171-6.2MW | 6.2 MW | 171.0 m | 105.0 m | Excel `4 H171-6.2MW` sheet (ρ=1.219) | ❌ Excel中仅有功率无Ct |

**H171-6.2MW 详细说明：**
Excel的`4 H171-6.2MW` sheet包含两组功率数据：
- 标准空气密度功率（ρ=1.225）
- 风场空气密度功率（ρ=1.219）

但**两列都是功率**，没有Ct列。因此仍使用CubePowerSimpleCt。

影响：这两台机型仅在嘉兴1号中各占1~2台（合计3/75=4%，集群中3/513=0.6%），对整体结果影响极小。

### 等级C：完全自动生成（8种）

| 机型 | 额定 | 直径 | 轮毂 |
|------|:---:|:---:|:---:|
| GWH230-8.5MW | 8.5 MW | 230.0 m | 120.0 m |
| Generic-12MW-211 | 12.0 MW | 211.0 m | 130.0 m |
| XD140-4MW | 4.0 MW | 140.0 m | 95.0 m |
| GW184-6.45MW | 6.45 MW | 184.0 m | 105.0 m |
| SL3000/90 | 3.0 MW | 90.0 m | 80.0 m |
| SL5000/155 | 5.0 MW | 155.0 m | 90.0 m |
| W6.5F-185 | 6.5 MW | 185.0 m | 105.0 m |
| SWT-6.25-175 | 6.25 MW | 175.0 m | 105.0 m |

---

## 四、完整代码架构

```
turbine_library.py
│
├── WS = np.arange(3.0, 25.5, 0.5)           ← 共享风速序列, 45点
│
├── _load_sheet_power_ct(sheet, col_w, col_p, col_c)  ← 从Excel提取+插值
│
├── 工厂函数
│   ├── make_XE148_4000()     → PowerCtTabular (技术协议数据, 硬编码)
│   ├── make_SWT_4_0_146()    → PowerCtTabular (技术协议数据, 硬编码)
│   ├── make_WD_6_25_172()    → PowerCtTabular (Excel WD sheet, Pchip插值)
│   ├── make_MySE6_45_180()   → PowerCtTabular (Excel MySE sheet, Pchip插值)
│   └── _make_simple(...)     → CubePowerSimpleCt (其余10种)
│
├── build_registry() → dict[name] → WindTurbine
│
└── TURBINE_REGISTRY  ← 全局单例, 供其他模块 import
```

---

## 五、验证结果 (ws=8 m/s)

| 机型 | 功率 (kW) | Ct | 等级 |
|------|:---:|:---:|:---:|
| XE148-4000 | 2,566 | 0.749 | A |
| SWT-4.0-146 | 2,412 | 0.808 | A |
| WD-SWT-6.25-172 | **3,298** | **0.791** | A ⬆ |
| MySE6.45-180 | **3,539** | **0.762** | A ⬆ |
| DF-7MW | 2,074 | 0.889 | B |
| H171-6.2MW | 1,837 | 0.889 | B |
| 其余8种 | V³近似 | 0.889 | C |

> ⬆ 标记为本次更新从等级B升级为等级A的机型。

---

## 六、改动的文件

| 操作 | 文件 | 说明 |
|:---:|------|------|
| 新建 | `src/utils/turbine_library.py` | 机型库核心模块 |
| 修改 | `src/utils/turbine_library.py` | WD+MySE从CubePowerSimpleCt升级为PowerCtTabular |
| 写入 | `workflow/step3_机型库搭建.md` | 本文件（更新） |
