# 步骤4：构建风资源分布（风速×风向联合频率）

> 完成时间：2026-05-18
> 环境：wakeflow_01 (PyWake 2.6.20)
> 核心文件：`src/utils/build_wind_resource.py`

---

## 一、目标

从嵊泗2号激光雷达全年测风数据中提取"风速×风向联合频率分布"，这是 PyWake AEP 计算的核心输入——每个风况 (wd, ws) 下的仿真功率需要乘以该风况的出现频率后加权求和。

## 二、数据来源

| 文件 | 内容 | 分辨率 | 测量高度 |
|------|------|:---:|:---:|
| `1-12月激光雷达风速.csv` | 测风塔2风速 (m/s) | 15分钟 | 70m |
| `1-11月激光雷达风向.xlsx` | 测风塔2风向 (°) | 15分钟 | 70m |

> 注：风向数据仅覆盖1-11月（12月仅前6天有数据但无法与风速配对），实际配对数据为 2022-01-01 ~ 2022-11-30。

## 三、处理逻辑

### 3.1 数据清洗

```
风速原始 32,640 行                    风向原始 32,608 行
    │                                      │
    ├─ 解析日期时间                         ├─ 解析日期时间
    ├─ 测风塔2风速(m/s)列                   ├─ 测风塔2风向(°)列
    ├─ 去除含'--'的字符串(2条)              ├─ 强制pd.to_numeric
    ├─ 过滤异常值 (0~50 m/s)                ├─ 过滤异常值 (0~360°)
    │                                      │
    有效: 26,940 条                         有效: 32,062 条
    │                                      │
    └────────── inner merge ────────────────┘
                    │
            配对数据: 26,398 条
         (2022-01-01 ~ 2022-11-30)
```

关键点：
- 风速和风向在两个独立文件中，需按 `(日期, 时间)` 做 inner join
- 风向列混入了2条 `'--'` 字符串，用 `pd.to_numeric(errors='coerce')` 处理
- 配对成功率 98%（26,398/26,940），2% 丢失来自时间戳不完全对齐

### 3.2 构建联合频率分布

```python
# 风向bins: 0, 5, 10, ..., 355 → 72个扇区 (步长5°, 与参考论文一致)
wd_bins = np.arange(0, 361, 5)

# 风速bins: 3, 4, 5, ..., 25 → 23个bin (步长1 m/s)
ws_bins = np.arange(3, 26, 1)

# 2D直方图 → 归一化为频率
hist, _, _ = np.histogram2d(df['wd'], df['ws'], bins=[wd_bins, ws_bins])
freq = hist / hist.sum()  # 总和=1
```

**结果矩阵维度：72 风向 × 23 风速 = 1,584 个风况**，其中 871 个非零（55% 覆盖率）。

### 3.3 Weibull 分布拟合

Weibull 分布是风电领域描述风速概率密度的标准模型，其 PDF 为：

$$f(v) = \frac{k}{A} \left(\frac{v}{A}\right)^{k-1} \exp\left[-\left(\frac{v}{A}\right)^k\right]$$

- **A (scale)**：尺度参数，与平均风速成正比，A ≈ mean_ws / Γ(1+1/k)
- **k (shape)**：形状参数，k 越大风速分布越集中（海上通常 k=2.0~2.5）

```python
from scipy import stats
shape, loc, scale = stats.weibull_min.fit(ws_all, floc=0)
A = scale   # Weibull scale (m/s)
k = shape   # Weibull shape
```

**拟合结果：A=7.74 m/s, k=2.49**

### 3.4 与 PyWake 的关系

在 PyWake 中，风资源通过 `Site` 对象传入。后续步骤将使用以下两种方式之一：

**方式 A — UniformWeibullSite (简单，适合快速验证)：**
```python
from py_wake.site import UniformWeibullSite
site = UniformWeibullSite(
    p_wd=wd_freq,   # 72个风向频率
    a=A,            # Weibull scale (m/s)
    k=k,            # Weibull shape
    ti=0.08,        # 湍流强度
)
```
局限：假设所有风向扇区内风速服从相同的 Weibull 分布。

**方式 B — XRSite (精细，适合最终仿真)：**
```python
from py_wake.site import XRSite
# 用联合频率矩阵 freq[72, 23] 构造 xarray Dataset
# 每个 (wd, ws) 组合有独立的概率权重
```
优势：保留风向和风速的完整联合分布信息。

## 四、结果摘要

| 参数 | 数值 | 说明 |
|------|:---:|------|
| 配对数据量 | 26,398 条 | 15分钟分辨率，~11个月 |
| Weibull A | **7.74 m/s** | 尺度参数 |
| Weibull k | **2.49** | 形状参数 |
| 平均风速 | **6.86 m/s** | 70m高度实测 |
| 参考值 (嘉兴1号90m) | 7.32 m/s | 高度和位置不同，量级一致 |
| 主导风向 | S, N, SE | 混合型风向特征 |

## 五、改动的文件

| 操作 | 文件 | 说明 |
|:---:|------|------|
| 新建 | `src/utils/build_wind_resource.py` | 风资源处理脚本 |
| 新建 | `data/processed/wind_resource/wind_freq_72x23.csv` | 联合频率矩阵 (72×23) |
| 新建 | `data/processed/wind_resource/wd_freq_72.csv` | 风向边缘频率 |
| 新建 | `data/processed/wind_resource/weibull_params.json` | Weibull拟合参数 |
| 新建 | `workflow/step4_风资源分布构建.md` | 本文件 |

## 六、已知限制

1. **12月风向数据缺失**（仅1-6日有记录但无法与风速配对），实际使用1-11月，占全年~91%
2. **单点测风**：仅嵊泗2号一个测风点代表整个杭州湾集群（东西~70km），论文局限性中需说明
3. **70m高度**：激光雷达在70m，而各机型轮毂高度在80~130m不等，风廓线外推需风切变指数（嘉兴1号报告 α=0.0916）
