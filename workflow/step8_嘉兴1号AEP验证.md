# 步骤8：嘉兴1号单场 AEP 验证

> 完成时间：2026-05-27
> 环境：wakeflow_01 (PyWake 2.6.20)
> 核心文件：`src/jiaxing1/aep.py`

---

## 一、目标

用嘉兴1号 SCADA 实际年发电量对比 PyWake 预测 AEP，作为嵊泗2号之后的第二个验证点，确认机型库中另外 4 种机型（XE148-4000、SWT-4.0-146、H171-6.2MW、DF-7MW）的混合风场能给出合理结果。

---

## 二、数据情况

### 2.1 风场配置

| 机型 | 台数 | 额定 | 编号 |
|------|:---:|:---:|------|
| SWT-4.0-146 | 34 | 4.0 MW | #1-30, #33-36 |
| H171-6.2MW | 2 | 6.2 MW | #31-32 |
| XE148-4000 | 38 | 4.0 MW | #37-74 |
| **合计** | **74** | **300 MW** | 缺#75坐标 |

### 2.2 SCADA 数据

| 机型 | 数据来源 | 格式 | 完整度 |
|------|------|:---:|:---:|
| SWT-4.0-146 (34台) | `嘉1上电4MW风机数据/1~12.csv`（逐月，含全部风机） | 10min，有功功率(kW) | 完整 |
| XE148-4000 (38台) | `哈电/37~74.xls`（逐台） | 10min，有功功率(kW) | 完整 |
| H171-6.2MW (2台) | `海装.xlsx` | 10min，#31 缺全年数据 | 仅#32的12月 |

### 2.3 风资源

**嘉兴1号没有可用的自由来流时间序列数据。** 可研报告中有 100m 测风塔（2012-2014 年）的统计分析结果（逐月平均风速、风切变、湍流强度等），但原始逐时刻风速风向数据未获取。

本次仿真使用**嵊泗2号 LiDAR 风频矩阵**（`wind_freq_72x23.csv`，A=7.74, k=2.49, 70m），与嘉兴1号实际位置相距约 30km。可研报告中嘉兴1号测风塔 90m 高度实测年均风速为 7.32 m/s，而嵊泗 LiDAR 70m 为 6.86 m/s——两地风况存在差异。

> 因此本步骤只能做 AEP 层面的对比，无法做逐风况 NMAE/NRMSE/CC 验证。

---

## 三、SCADA 发电量提取

### 3.1 提取方法

从三类 SCADA 文件分别提取有功功率（kW），按 10 分钟间隔累加：

$$E = \sum P_i \times \frac{10}{60} \quad \text{(kWh)}$$

### 3.2 结果

| 机型 | 台数 | SCADA 年发电量 (GWh) |
|------|:---:|:---:|
| SWT-4.0-146 | 34 | 355.2 |
| XE148-4000 | 38 | 366.9 |
| H171-6.2MW | 1 (#32 仅12月) | 1.65 |
| **合计（可提取部分）** | **73** | **~724** |

> #31 海装全年数据缺失，以 #32 全年估算约 20 GWh，SCADA 全年估算约 744 GWh。

---

## 四、PyWake 仿真结果

### 4.1 仿真参数

与步骤5（嵊泗2号 AEP）完全一致：

| 参数 | 取值 |
|------|------|
| 风况数 | 876（72风向 × 23风速，非零频率） |
| 尾流模型 | Bastankhah_PorteAgel_2014, k=0.032455 |
| AEP 计算 | 显式扫参 + 手动风频加权 |
| 风资源 | 嵊泗2号 LiDAR 风频矩阵 |
| 耗时 | 16 秒 |

### 4.2 AEP 结果

| 指标 | 数值 |
|------|:---:|
| AEP | **922.37 GWh** |
| 尾流效率 | 84.3% |
| 尾流损失 | 15.7% |
| 等效满发小时 | 3,070 h |

| 机型 | AEP (GWh) | 台数 | 单台 (MWh) |
|------|:---:|:---:|:---:|
| SWT-4.0-146 | 413.6 | 34 | 12,163 |
| H171-6.2MW | 42.9 | 2 | 21,462 |
| XE148-4000 | 465.9 | 38 | 12,260 |

---

## 五、对比与讨论

### 5.1 PyWake vs SCADA

| 来源 | AEP (GWh) |
|------|:---:|
| PyWake 预测 | 922.4 |
| SCADA（可提取 73 台） | ~724 |
| SCADA（估算补 #31） | ~744 |
| **PyWake / SCADA(估)** | **~124%** |

### 5.2 与嵊泗2号对照

| 指标 | 嵊泗2号 | 嘉兴1号 |
|------|:---:|:---:|
| PyWake/SCADA | **85.8%** | **~124%** |
| 尾流损失 | 11.0% | 15.7% |
| 等效满发 | 2,920 h | 3,070 h |
| 风资源 | **自有 LiDAR** | 嵊泗2号 LiDAR（借用的） |
| SCADA 完整度 | 完整 | 缺 #31 全年 |

### 5.3 差异来源分析

两个风场一个偏低 14%、一个偏高 24%，**不可能是模型本身的系统性偏差**。差异更可能来自：

1. **风资源不匹配（主因）**：嘉兴1号用的是嵊泗2号 LiDAR 数据。嵊泗 LiDAR 70m 年均 6.86 m/s，嘉兴1号测风塔 90m 年均 7.32 m/s——嘉兴实际风更大，PyWake 用偏弱的风算出来的 AEP 应该偏低，但实际反而偏高，说明风资源差异不是唯一因素。

2. **SCADA 可能包含停机/限电时段**：PyWake 假设风机全年无故障运行，SCADA 实际有运维损失、电网限电等。这部分差异在嵊泗2号上也存在（Bias=+11.3%）。

3. **机型曲线差异**：XE148-4000 的功率/Ct 来自技术协议，可能与实际运行有偏差。

---

## 六、结论

**嘉兴1号不能作为独立的模型验证锚点。** 原因：缺自有风资源时间序列 + SCADA 不完整。论文中应仅以嵊泗2号 SCADA 验证（步骤5-6）作为模型可信度的唯一锚点，嘉兴1号的 PyWake AEP 作为集群 S0 中各风场的一行结果。

### 论文表述建议

> "Model validation was performed against SCADA data from the Shengsi-II wind farm, where concurrent LiDAR measurements provided free-stream inflow conditions. The model reproduces the annual energy production within 85.8% of the measured value, with a Pearson correlation coefficient of 0.788 at the per-condition level. For the remaining 13 farms in the cluster, no independent free-stream measurements were available; their AEP predictions rely on the same wind resource distribution and model parameters, and should be interpreted as relative rather than absolute estimates."

---

## 七、产出

| 产出 | 路径 |
|------|------|
| 仿真脚本 | `src/jiaxing1/aep.py` |
| AEP 结果 | `results/jiaxing1/aep.json` |

---

## 八、后续

本步骤暂结。如需加强验证，需要获取嘉兴1号测风塔（100m, 2012-2014）的原始逐时刻风速风向数据，方可做逐风况 NMAE 验证。
