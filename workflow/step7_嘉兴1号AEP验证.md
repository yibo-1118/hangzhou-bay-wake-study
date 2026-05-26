# 步骤7：嘉兴1号单场 AEP 验证

> 开始时间：待定
> 环境：wakeflow_01 (PyWake 2.6.20)
> 核心文件：`src/validation/validate_jiaxing1.py`（待创建）

---

## 一、目标

用嘉兴1号 SCADA 实际年发电量验证 PyWake 模型在**多机型混合风场**上的 AEP 预测能力，作为嵊泗2号之后的第二个独立验证点。

与嵊泗2号验证的关系：

| 维度 | 嵊泗2号（步骤5-6） | 嘉兴1号（步骤7） |
|------|:---:|:---:|
| 风机台数 | 63 | 74（缺75号坐标） |
| 机型 | 2种（WD + MySE） | **4种**（SWT + H171 + XE148 + DF） |
| 自由来流 | ✅ LiDAR 时间序列 | ❌ 仅有可研报告统计值 |
| 验证层级 | 单风况 (NMAE/CC) + AEP | **仅 AEP** |
| 验证机型等级 | A (功率+Ct实测) | A (2种) + B (2种，Ct缺失) |

**核心价值：** 嘉兴1号覆盖了机型库中另外4种机型，且包含2种等级B机型（H171-6.2MW、DF-7MW，只有功率没有Ct），验证了等级B机型对AEP的影响在可接受范围内。

---

## 二、数据情况

### 2.1 已有数据

| 数据 | 路径 | 内容 |
|------|------|------|
| UTM坐标 | `data/processed/unified_utm/嘉兴1号_UTM51N.csv` | 74台（缺75号DF-7MW） |
| 机型映射 | `data/processed/WT_tbl/farm_turbine_map.json` | 逐台编号→机型已确认 |
| SCADA | `data/raw/嘉兴一号/` | 75台，10min，2022全年 |
| 可研报告 | `data/raw/嘉兴一号/嘉兴1号可研报告/` | Weibull参数、风玫瑰、空气密度 |
| 机型技术协议 | `data/raw/嘉兴一号/风机和塔筒技术协议合集/` | 功率曲线（已录入机型库） |

### 2.2 缺失数据

| 缺项 | 影响 | 应对 |
|------|------|------|
| **自由来流时间序列** (LiDAR/测风塔逐时刻) | 无法做逐风况NMAE验证 | 仅做AEP汇总对比 |
| **嘉兴1号75号风机坐标** | 缺少1台DF-7MW的坐标 | 占全场1.3%，对AEP影响极小 |
| **嘉兴1号 SCADA 年发电量汇总值** | 无对比基准 | 从SCADA数据汇总计算或从可研报告提取 |

### 2.3 风资源

嘉兴1号无逐时刻自由来流时间序列，风资源输入有三种选择：

| 方案 | 做法 | 优点 | 缺点 |
|:---:|------|------|------|
| A | 复用嵊泗2号 LiDAR 风频矩阵 | 已有完整72×23联合频率 | 两场相距~30km，风况有差异 |
| B | 用可研报告 Weibull(A, k) + 风向玫瑰构建 | 用嘉兴1号自身数据 | 假设风速-风向独立 |
| C | ERA5 再分析数据提取嘉兴1号位置风频 | 空间代表性强 | 分辨率粗(0.25°)，需额外处理 |

**推荐先用方案A跑通**（同在杭州湾，风况相似），必要时用方案B做敏感性对比。

---

## 三、操作步骤

### 3.1 加载坐标和机型

```
嘉兴1号 UTM 坐标 (74台)
    │
    └── 逐台机型分配:
        1~30:  SWT-4.0-146     (等级A, 功率+Ct实测)
        31~32: H171-6.2MW      (等级B, 有功率缺Ct)
        33~36: SWT-4.0-146     (等级A)
        37~74: XE148-4000      (等级A, 功率+Ct实测)
        [75]: DF-7MW           (等级B, 缺坐标, 跳过)
```

### 3.2 构建 PyWake 模型

```python
from src.utils.turbine_library import TURBINE_REGISTRY
from py_wake.literature.gaussian_models import Bastankhah_PorteAgel_2014
from py_wake.site import UniformWeibullSite
from py_wake.wind_turbines import WindTurbines

# 机型列表
wt_list = []
for i in range(1, 75):  # 1~74
    if i <= 30:
        wt_list.append(TURBINE_REGISTRY['SWT-4.0-146'])
    elif i <= 32:
        wt_list.append(TURBINE_REGISTRY['H171-6.2MW'])
    elif i <= 36:
        wt_list.append(TURBINE_REGISTRY['SWT-4.0-146'])
    else:
        wt_list.append(TURBINE_REGISTRY['XE148-4000'])

wts = WindTurbines.from_WindTurbine_lst(wt_list)

# 风资源（方案A：复用嵊泗2号风频矩阵）
site = UniformWeibullSite(p_wd=np.ones(72)/72, a=np.full(72, 7.74),
                          k=np.full(72, 2.49), ti=0.08)

wfm = Bastankhah_PorteAgel_2014(site, wts, k=0.032455)
```

### 3.3 计算 AEP

与步骤5（嵊泗2号AEP）相同的显式扫参+手动加权方法：
- 72风向 × 23风速 = 876个非零风况
- 逐一调用 `wfm(x, y, wd, ws)`
- `AEP = Σ power × prob × 8760`

### 3.4 对比验证

对比 PyWake AEP 与 SCADA 实际年发电量。预期偏差与嵊泗2号类似（10-20%），主要误差来源：

1. 风资源代表性（复用嵊泗2号 LiDAR ≠ 嘉兴1号实际来流）
2. 等级B机型Ct缺失（H171-6.2MW、DF-7MW使用CubePowerSimpleCt的恒定Ct=8/9）
3. 缺75号风机
4. 稳态模型固有局限

---

## 四、检查点

- [ ] 74台风机全部加载，4种机型映射正确
- [ ] AEP 数值在合理量级（嘉兴1号 ~300MW 装机，预计 AEP ~800-1000 GWh）
- [ ] PyWake AEP vs SCADA 偏差与嵊泗2号（83.6%）可比
- [ ] 等级B机型（DF-7MW 1台、H171-6.2MW 2台）对全场AEP贡献<5%，Ct缺失的影响可控

---

## 五、产出

| 产出 | 路径 | 用途 |
|------|------|------|
| AEP结果JSON | `results/tables/jiaxing1_aep.json` | 论文验证部分第二数据点 |
| 验证对比表 | — | 与嵊泗2号验证合并为一个验证总表 |

---

## 六、后续

完成本步骤后，进入步骤8：组装12风场完整集群布局S0。
