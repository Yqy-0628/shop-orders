# 该订多少 · 小店订货决策台

管理信息系统课程项目（2 人组）。核心问题：**一家小店该订多少？**

## 跑起来

```powershell
python scripts/make_demo_data.py   # 生成 84 天仿真流水（20 个 SKU）
python scripts/build_db.py         # 建库灌数
streamlit run app.py               # 打开 http://localhost:8501
```

账号：`boss / 123456`（店主）、`clerk / 123456`（店员，看不到进价与毛利）。

**在线演示**：https://shop-orders-abzg9fbinv4lmvnyujbreo.streamlit.app

队友上手步骤见 [docs/队友使用说明.md](docs/队友使用说明.md)。

## 页面

| 页面 | 作用 |
|---|---|
| 订货决策 | 日终看次日：预测 → 三档 → 确认实订 → 按供货商导出采购单 / 生产计划 |
| 收银结算 | 扫码开单结账、售罄登记、询价登记 |
| 标签打印 | 全量标签工作单，正价与临期处理价两档，A4 或卷纸 |
| 经营分析 | 销售与毛利、报损分析、缺货损失、预测准确性 四块复盘 |
| 系统设置 | 商品清单与新增、批量导入、历史流水、账号 |

## 数据说明

`make_demo_data.py` 生成的是**参数化仿真数据**，没有任何一条来自真实门店。

- 真实的部分：报童模型公式、需求截断的机制、品类与保质期的逻辑关系。
- 编的部分：每一个销量、每一次售罄时刻、每一张进货单。
- 参数（进价 3.1 / 售价 9.0 / 残值 2.4 / μ 13 / σ 4）：**是为了让演示成立而选取的假设值，
  量级参考常见零售区间，但没有逐项核对出处。答辩前必须二选一：换成可引用的来源，
  或在 PPT 上明确写“假设值”。**

订货策略固定为“上周同星期卖多少订多少 +8%”，用来复现小店的典型行为。
随机种子固定（42），任何人重跑都会得到同一份数据。

## 三张图（第 12 周要交）

```powershell
python scripts/draw_diagrams.py
```

| 文件 | 用途 |
|---|---|
| `docs/ipo.png` | 输入 / 处理 / 输出，三列各 4 项 |
| `docs/er.png` | 六张表、主外键、1:N 关系 |
| `docs/flow.png` | 进货 → 收银 → 售罄判断 → 需求补齐 → 订货 → 次日到货 |

图是用 Pillow 画的，改文字直接改 `draw_diagrams.py` 里的列表，重跑即可。

## 校验

```powershell
python verify.py                          # 缺货率、报损率、缺货/报损倍数
python smoke.py                           # 两个角色 × 六个页面，无异常
python scripts/backtest_truncation.py     # 截断实验：补齐算法到底有没有用
```

### 截断实验（答辩最硬的一张图）

```
python scripts/backtest_truncation.py
```

把日销量按小时铺开、模拟“订少了中途售罄”，再比较两种需求估计：

| 方法 | 平均绝对误差 | 系统偏差 |
|---|---|---|
| 只看销量（多数 POS 的做法） | 6.8% | −6.6%（系统性低估） |
| 售罄补齐 | 1.6% | 0.0% |

输出 `data/truncation.svg`（可直接放进 PPT）和 `truncation_result.csv`。

**真数据版**：把 UCI Online Retail 的 `online+retail.zip` 放到 `data/`，
先跑 `python scripts/from_uci.py` 生成 `data/uci_daily.csv`，
再跑 `backtest_truncation.py`，就会用真实流水替换掉合成序列。
（本机下载时服务器在 300KB 处断开，未跑通，需在正常网络下重试。）

**这个实验的局限**：日内分布是假设的，所以“误差降到 1.6%”有循环论证成分。
它能证明**方向对**（截断会系统性低估、补齐能纠正），不能证明**幅度**。
真值要靠三天实地观察补。

## 目录

```
core/     纯逻辑：报童公式、售罄补齐、反事实、指标、登录
pages/    五个页面
scripts/  造数据、建库
data/     schema.sql + csv + seed.db（只读种子；本地首次运行复制为 shop.db）
```

`core/` 不依赖 Streamlit，可在命令行单独测试——这是“可测试”的证据。
