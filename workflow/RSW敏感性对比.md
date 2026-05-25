# RSW 风轮等效风速敏感性对比

> 完成时间：2026-05-25
> 环境：wakeflow_01 (PyWake 2.6.20)
> 核心文件：`src/validation/compare_rsv_rotor_avg.py`

---

## 一、背景

当前 PyWake 计算下游风机有效风速时，默认取**风轮中心单点**的风速亏损（`rotorAvgModel=None`，即 `RotorCenter`）。导师提出使用 **RSW（Rotor Equivalent Wind Speed，风轮等效风速）** 方法：在风轮扫风面上取多个采样点，对每个点的风速做三次方平均（P ∝ v³），得到等效风速后再查功率曲线。

PyWake 已内置此功能，即 `WSPowerRotorAvg(CGIRotorAvg(7))` —— 在风轮面上取 7 个 Gauss 积分点，按公式计算：

$$WS_{eff} = \left( \frac{1}{n}\sum_{i=1}^{n} (WS\_free - deficit_i)^3 \right)^{1/3}$$

本次测试的目的：在嵊泗2号单场上对比 RotorCenter 与 RSW 两种方案的 AEP 差异，判断是否有必要在全集群仿真中切换为 RSW。

---

## 二、测试方法

### 2.1 对照设置

| 方案 | 代码 | 说明 |
|------|------|------|
| RotorCenter（当前） | `Bastankhah_PorteAgel_2014(site, wts, k=0.032455)` | 风轮中心单点 |
| RSW | `Bastankhah_PorteAgel_2014(site, wts, k=0.032455, rotorAvgModel=WSPowerRotorAvg(CGIRotorAvg(7)))` | 风轮面7点三次方平均 |

### 2.2 对比维度

- **单风况层面**：6 个代表性风况（覆盖 N/E/S/W 四个主方向 + 低/中/高三个风速段），对比全场总功率和逐台功率
- **流场层面**：一个风向下的尾流流场 WS_eff 分布差异
- **全年 AEP 层面**：876 个非零风况逐一仿真，实测风频加权

---

## 三、结果

### 3.1 单风况对比

| 风况 | RotorCenter 总功率 | RSW 总功率 | 差异 | 方向 |
|------|:---:|:---:|:---:|------|
| wd=0°, ws=8.5 (N风) | 217,687 kW | 220,626 kW | **+1.35%** | RSW 更高 |
| wd=90°, ws=8.5 (E风) | 218,683 kW | 215,063 kW | **-1.66%** | RSW 更低 |
| wd=180°, ws=8.5 (S风) | 217,766 kW | 220,659 kW | **+1.33%** | RSW 更高 |
| wd=270°, ws=8.5 (W风) | 218,658 kW | 214,726 kW | **-1.80%** | RSW 更低 |
| wd=270°, ws=5.5 (低速) | 54,506 kW | 53,475 kW | **-1.89%** | RSW 更低 |
| wd=270°, ws=12.5 (近额定) | 393,750 kW | 393,750 kW | **0.00%** | 无差异 |

**规律：** RSW 对处于尾流边缘的风机影响最大（单台可达 ±5-10%），对自由来流或完全被尾流覆盖的风机影响小；额定风速以上无影响（功率已饱和）。不同风向下 RSW 修正的方向不一致（有的正有的负），取决于尾流中心和风轮中心的相对位置。

### 3.2 逐台差异示例（wd=270°, ws=8.5 m/s）

```
风机#1 (前缘，自由流):      0 kW  (0.0%)   ← 自由流，无差异
风机#2 (尾流边缘):      -130 kW (-4.2%)   ← 风轮中心处于尾流外缘，RSW捕捉到更多亏损
风机#7 (尾流深处):      -190 kW (-5.6%)   ← 单点法在尾流中心，RSW在边缘取到更高速区
```

### 3.3 全年 AEP

| 指标 | RotorCenter（当前） | RSW | 差异 |
|------|:---:|:---:|:---:|
| AEP | 1,135.95 GWh | 1,144.98 GWh | **+9.03 GWh (+0.79%)** |
| 尾流效率 | 86.8% | 87.5% | +0.7 pp |
| vs SCADA (1358.7 GWh) | 83.6% | 84.3% | +0.66 pp |
| 尾流损失 | 13.2% | 12.5% | -0.7 pp |

### 3.4 计算性能

| 场景 | RotorCenter (单风况) | RSW (单风况) | 比值 | 876风况 AEP |
|------|:---:|:---:|:---:|:---:|
| 嵊泗2号 (63台) | ~0.011s | ~0.014s | ~1.3x | ~24s |
| 集群 S0 (513台, 预估) | ~0.7s | ~1.0s | ~1.4x | ~15 min |

> 值得注意的是实测 ratio 仅 ~1.3x 而非理论上的 ~7x（7个积分点），因为 PyWake 内部对尾流计算有批量化优化，仿真开销的主体不只在取点数上。

---

## 四、结论

**RSW 对全年 AEP 的影响仅 +0.79%（约 9 GWh），完全淹没在模型验证误差（NMAE=22.7%, 偏差~16.4%）中。** 不同风向下 RSW 修正方向不一致（±1.5-2%），全年加权后几乎相互抵消。

**决定：不切换为 RSW，维持当前的 RotorCenter 方案。** 理由：

1. **精度收益可忽略**：+0.79% 的 AEP 差异远小于模型系统性偏差，对本研究的核心目标（S0/S1/S2 相对比较）无实质影响
2. **计算量增加不划算**：集群仿真耗时增加 ~40%，在偏航优化阶段（迭代求解 × 多阈值 × 多风向）累积效应明显
3. **论文中可作为敏感性检验提及**：表明已检验过风轮等效风速方法对结论的影响，确认不显著，这本身就是方法严谨性的加分项

### 论文表述建议

> "Throughout this study, the effective wind speed at each turbine is taken at the rotor center (RotorCenter). A sensitivity test using the rotor equivalent wind speed method (WSPowerRotorAvg with CGIRotorAvg(7), i.e., power-weighted averaging over seven Gauss quadrature points across the rotor disk) was conducted for the Shengsi-II farm. The resulting annual energy production differed by less than 1%, confirming that the rotor-average treatment does not materially affect the cluster-scale relative comparisons that form the core of this study."

---

## 五、改动的文件

| 操作 | 文件 | 说明 |
|:---:|------|------|
| 新建 | `src/validation/compare_rsv_rotor_avg.py` | RSW 对比测试脚本 |
| 新建 | `results/tables/rsv_comparison.json` | 对比结果 JSON |
| 新建 | `workflow/RSW敏感性对比.md` | 本文件 |
