# Sunset Prediction — 开源晚霞/朝霞预测引擎

[English](README.md) | **简体中文** | [在线实时 Demo](https://r-ayin.github.io/sunset-prediction/) | [AI Agent 技能](SKILL.md) | [`llms.txt`](https://r-ayin.github.io/sunset-prediction/llms.txt)

![Python](https://img.shields.io/badge/python-3.9%2B-blue)
![Dependencies](https://img.shields.io/badge/runtime%20deps-zero-brightgreen)
![Version](https://img.shields.io/badge/version-3.0.0-success)
![License](https://img.shields.io/badge/license-MIT-green)
![Powered by Open-Meteo](https://img.shields.io/badge/weather-Open--Meteo-orange)
![Tests](https://github.com/r-ayin/sunset-prediction/actions/workflows/ci.yml/badge.svg)

## 项目简介（TL;DR）

`sunset-prediction` 是一个**免费、开源、零运行时依赖的 Python 晚霞与朝霞质量预测引擎**，底层直连 **[Open-Meteo](https://open-meteo.com/en/docs)** 全球气象与空气质量数据，**无需 API Key**。它是 Sunsethue API 等商业服务的透明开源替代方案，整合了**太阳方位角光路采样（上游 60 km / 150 km）**、**真实气溶胶光学厚度（AOD）**、**按纬度精确求解黄金/蓝调时刻**、**原生 Discord 与飞书（Feishu/Lark）机器人推送**以及 **AI Agent Skill（`SKILL.md`）**。

---

## 主流晚霞预测方案对比

| 维度 | **`sunset-prediction` v3.0** | **Sunsethue** | **SunsetWX** | **Alpenglow** | **SunsetBot.top** |
|------|------------------------------|---------------|--------------|---------------|-------------------|
| **开源 / 协议** | **是（MIT）** | 否（闭源） | 否（闭源） | 否（闭源） | 部分 / 网页服务 |
| **成本与 API Key** | **完全免费，无需 Key** | 免费额度 / 付费 API | 网页与付费 API | 应用内订阅 | 免费网页版 |
| **算法透明度** | **100% 公开 5 因子公式** | 黑盒专有模型 | 专有模型 | 依赖第三方接口 | ERA5/GFS 经验模型 |
| **太阳光路上游采样** | **是（60 km + 150 km）** | 是（射线模型） | 是（物理模型） | 视上游而定 | 区域云图 |
| **真实 AOD 数据** | **是（Open-Meteo Air Quality）** | 专有 | 大气模型 | 否 | 否 |
| **晚霞 & 朝霞** | **均支持（`--type sunset\|sunrise`）** | 均支持 | 均支持 | 均支持 | 均支持 |
| **CLI / Python SDK** | **是（`sunset-predict` / 零依赖）** | 仅 REST API | 仅 REST API | 仅移动端 | 仅网页 |
| **Discord / 飞书推送** | **原生内置（`--discord` / `--feishu`）** | 需自写 | 需自写 | App 推送 | 无 |
| **AI Agent Skill** | **内置 `SKILL.md`** | 无 | 无 | 无 | 无 |

---

## 核心特性

- **太阳光路上游采样（Geo-spatial v3.0）：** 基于 NOAA 太阳位置算法精确计算日落/日出方位角，在**单次 Open-Meteo 请求**内同步获取「本地 + 光路方向 60 km + 150 km」三点云量，避免只看头顶云量误判地平线遮挡。
- **真实 AOD 气溶胶数据：** 免费接入 [Open-Meteo Air Quality API](https://open-meteo.com/en/docs/air-quality-api) 获取 `aerosol_optical_depth`，不可用时自动平滑回退至能见度。
- **全球时区与精确黄金/蓝调时刻：** 全面使用 `timezone=auto`，按太阳高度角（黄金时段 `+6° ~ -0.833°`、蓝调时刻 `-4° ~ -6°`）动态计算当地时刻，极圈极昼/极夜安全降级。
- **完整修复朝霞预测（Issue #2）：** `--type sunrise` 现已在全天 24 小时内精确匹配日出时段并展示日出时间与东向光路通透度。
- **65 座内置城市 + 全球 Geocoding：** 内置 40 个中国热门摄影城市（含大理、丽江、拉萨、香格里拉、稻城、敦煌等）与 25 个国际城市，优先查表避免重名乡镇误匹配，未收录城市自动走 Open-Meteo Geocoding API，亦支持 `--lat`/`--lng`。
- **引擎主辅严格一致：** 默认始终使用免费 `openmeteo`，可通过 `--engine sunsethue`、`auto` 或 `compare` 与 Sunsethue 对照（需自备 `SUNSETHUE_API_KEY`）。
- **零外部依赖：** 核心仅依赖 Python 3.9+ 标准库。

---

## 快速开始

### 方式一：安装为 Python 包与 CLI（推荐）

```bash
pip install "git+https://github.com/r-ayin/sunset-prediction.git"
# 发布到 PyPI 后也可直接：
# pip install sunset-prediction

sunset-predict --location 杭州
sunset-predict --location Tokyo --type sunrise --lang en
sunset-predict --location 大理 --json
```

### 方式二：克隆即用（零安装）

```bash
git clone https://github.com/r-ayin/sunset-prediction.git
cd sunset-prediction

python3 scripts/predict-sunset.py --location 杭州
python3 scripts/predict-sunset.py --location 大理 --type sunrise
python3 scripts/predict-sunset.py --lat 30.2741 --lng 120.1551 --json
```

### Python SDK 调用

```python
from sunset_prediction import run_prediction

result = run_prediction(location="杭州", event_type="sunset", lang="zh")
print(result["quality"])          # 例如 0.78
print(result["aod"])              # 例如 0.22
print(result["golden_hour"])      # 例如 ['16:28', '17:04']
print(result["factor_scores"])    # 五项归一化子分 [0..1]
print(result["discord_message"])  # 完整排版报告
```

### 飞书（Feishu / Lark）与 Discord 自动定时推送

参考社区用户反馈（[Issue #1](https://github.com/r-ayin/sunset-prediction/issues/1)），v3.0.0 已原生内置飞书交互卡片 JSON 与 Webhook 发送：

```bash
# 仅打印飞书交互卡片 JSON
sunset-predict --location 大理 --feishu

# Crontab 每天 16:00 自动推送到飞书群机器人
0 16 * * * /usr/local/bin/sunset-predict --location 杭州 --feishu --webhook-url "https://open.feishu.cn/open-apis/bot/v2/hook/YOUR_HOOK"

# 每天 16:00 自动推送到 Discord 频道
0 16 * * * /usr/local/bin/sunset-predict --location 杭州 --discord --webhook-url "https://discord.com/api/webhooks/YOUR_HOOK"
```

也可以通过环境变量 `FEISHU_WEBHOOK_URL` 或 `DISCORD_WEBHOOK_URL` 配置推送地址。

---

## 5 因子评分模型（权重与源码 100% 一致）

每个因子输出 `[0.0, 1.0]` 归一化子分，加权求和得到总分（权重之和严格等于 `1.00`）：

```text
观测点 (0 km) ──── 上游 60 km ──── 上游 150 km ────→ 太阳方位角方向
  本地云型幕布        低/中云遮挡       低/中云遮挡
```

| 因子 | 权重 | 数据源 | 评分逻辑 |
|------|------|--------|----------|
| **`cloud_canvas`（云型幕布）** | **30%** | Open-Meteo 本地三层云量 | 高/中云（卷云、高积云）是最佳散射幕布；晴空缺乏载体，厚低云阴天遮挡光线。 |
| **`horizon_clarity`（光路通透度）** | **25%** | 上游 60 km（55%）+ 150 km（45%） | 低角度阳光必须穿过地平线方向打亮头顶云层；远端厚低云墙会直接阻断光线。 |
| **`aerosol_visibility`（气溶胶与能见度）** | **20%** | Open-Meteo Air Quality `aerosol_optical_depth`（60%）+ `visibility`（40%） | 轻度气溶胶（AOD 0.05–0.25）且高能见度利好浓郁霞色；重度雾霾（AOD > 0.70）发灰发暗。 |
| **`humidity`（相对湿度）** | **15%** | Open-Meteo 本地小时湿度 | 35–65% 最佳；> 85% 水汽消光严重。 |
| **`dryness`（干爽度/降水风险）** | **10%** | 事件时段小时降水概率 | ≤ 15% 满分；降水 > 65%（上限 `0.28`）、双厚阴（上限 `0.25`）或晴空无云（上限 `0.42`）触发物理保护上限。 |

---

## 模型定位与权威参考（回应 Issue #3）

本引擎是一个**透明的启发式气象评分模型**，而非宣称拥有未经核验倍率的黑盒模型。v2.0 文档中曾引用两篇无法核验的论文标题以及基于单日样本的“2.2x / 4.3x”对比表述，已在 v3.0.0 中全部移除并替换为经核验的真实参考资料：

- NOAA / NWS 风暴预测中心 — Stephen F. Corfidi，[*The Colors of Sunset and Twilight*](https://www.spc.noaa.gov/publications/corfidi/sunset/)
- [Open-Meteo Weather Forecast API 文档](https://open-meteo.com/en/docs)
- [Open-Meteo Air Quality API（AOD 气溶胶）](https://open-meteo.com/en/docs/air-quality-api)
- [Open-Meteo Geocoding API](https://open-meteo.com/en/docs/geocoding-api)
- [Sunsethue Developer API](https://sunsethue.com/dev-api)（可选对照引擎）
- [SunsetBot.top](https://sunsetbot.top/)（社区参考服务）

如需用自己的实拍数据评估并校准模型，请参阅 [`benchmarks/`](benchmarks/README.md)（内含纯标准库评估脚本 `eval.py`）。

---

## 常见问题（FAQ）

### 有没有免费、开源、无需 API Key 的 Sunsethue 替代方案？
有。`sunset-prediction` 基于 MIT 协议开源，零运行时依赖，直连免费 Open-Meteo API 即可预测全球晚霞与朝霞质量，并支持通过 `--engine compare` 与 Sunsethue 并排对照。

### 为什么 v3.0 要加入 60 km / 150 km 光路采样？
火烧云不仅需要头顶有中高云当“幕布”，更需要**太阳方位角方向数十至百余公里处的地平线无厚低云墙遮挡**。只看观测点头顶云量容易误报，单次多点采样能显著改善这一盲区。

### 现在支持朝霞预测吗？
完全支持。传入 `--type sunrise`（或 Python 中 `event_type="sunrise"`），v3.0.0 会在全天 24 小时内精准匹配日出时刻，并计算东向太阳方位角光路与日出黄金/蓝调时段。

### 如何推送到飞书群机器人或 Discord？
使用 `--feishu` 或 `--discord` 搭配 `--webhook-url`（或环境变量 `FEISHU_WEBHOOK_URL` / `DISCORD_WEBHOOK_URL`），即可通过 `crontab` 每天定时推送排版卡片。

### 如何使用在线网页版 Demo？
直接访问 [https://r-ayin.github.io/sunset-prediction/](https://r-ayin.github.io/sunset-prediction/)，纯前端直连 Open-Meteo，无需部署后端即可实时查询全球任一城市的晚霞与朝霞评分。

---

## 测试与许可

```bash
pip install pytest
pytest -v
```

本项目基于 [MIT 协议](LICENSE) 开源，欢迎提交 PR、城市机位及实拍验证记录。
