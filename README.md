# 个股分析 · Stock analysis

**在线版 · Live site: https://cloryz.github.io/stock-signals/** （仅美股，US stocks only）

在自己电脑上运行的股票分析网页，支持美股和沪深 A 股，中英文可切换。仅供学习，不构成投资建议。

A stock analysis page that runs on your own computer. It covers US and mainland China stocks, in Chinese and English. For learning only, not investment advice.

## 内容

| 页面 | 看什么 |
|---|---|
| 短线 | 均线和 MACD 的走势强弱、未来 20 个交易日的价格区间、大涨大跌的概率、重大公告、财务状况 |
| 长线 | 含分红的收益、波动、夏普比率、最大回撤；公司成长；现金流折现（FCFF + WACC）；CAPM 的 Beta 和 Alpha；VaR 和 ES |
| 同行 | 与最多 4 家同类公司比较成长、盈利、估值和风险 |

## 运行

需要 Python 3.13 或更新的版本。

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python serve.py
```

然后打开 http://localhost:8766 。支持 Mac 和 Linux，暂不支持 Windows。

没有密钥时只能查看苹果。查看其他美股：在 [twelvedata.com](https://twelvedata.com/register) 注册免费密钥，在本文件夹新建 `key.txt`，只放密钥。`key.txt` 已写入 `.gitignore`，请不要上传。

## 数据来源

| 数据 | 来源 |
|---|---|
| 美股股价 | Twelve Data（免费版每分钟 8 次） |
| 美股财报和公告 | 美国证监会 SEC EDGAR |
| A 股股价和财报 | BaoStock |
| A 股公告 | 巨潮资讯 |
| 无风险利率 | 美国三个月国债利率（TB3MS），存于 `rf.json` |

股价数据不能转发，所以仓库和在线版里都没有股价。本机版运行时由程序下载到本机；在线版的股价图由 TradingView 提供，完整版使用访客自己的密钥，在访客的浏览器里计算。

## 检验结果

- **走势强弱不能预测涨跌。** 60 只美股，2010–2026 年：20 个交易日后上涨的比例，偏强时 56%，偏弱时 58%，平时 57%。
- **早期提示多数是误报。** 美股 72%，A 股 62%。
- **大涨、大跌的概率有一定区分能力。** 用没有参与训练的年份和股票检验，AUC 约 0.65 到 0.73（0.5 相当于随机）。
- **可以延续的长线指标**：波动、净利率，以及较弱的营收增长。利润增长、夏普比率和市盈率不能预示之后的结果。

## 局限

- 检验用的股票都是目前仍在上市的公司，没有包含已退市的公司，结果可能偏乐观。
- 现金流折现对假设很敏感，折现率相差 1 个百分点，结果可能相差一到三成。
- A 股的无风险利率是假设的每年 2%。
- 财报科目由程序自动识别，个别公司可能缺少数字或不准，请以公司原始文件为准。

## 文件

| 文件 | 作用 |
|---|---|
| `serve.py` | 启动本机网页 |
| `stock.py` | 取数、技术指标、财报 |
| `long.py`、`risk.py` | 长线表现、估值、CAPM、VaR |
| `model.py`、`train.py`、`model.json` | 概率模型及其训练 |
| `peers.py`、`news.py` | 同行对比、公告 |
| `site/index.html` | 本机版网页，由 `source/page.py` 生成 |
| `docs/` | 在线版网站，由 `public/build.py` 和 `public/page.py` 生成 |
| `public/` | 在线版的数据整理和专用代码 |
| `checks/`、`exam.py`、`grow.py` | 检验用的脚本，需要自行下载股价数据后才能运行 |
