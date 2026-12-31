# 智联「新媒体运营」岗位相对高薪识别分类器

《大数据与人工智能》课程核心实践作业 —— 分类器建模与评测（2 人小组，占课程总成绩 30%）。
对标岗位：**新媒体运营**；数据全部来自**智联招聘公开在招岗位**，真实采集、可溯源、零编造。

---

## 一键复现（核心指标复算）

```bash
C:\Users\30214\AppData\Local\Programs\Python\Python312\python.exe scripts/run_eval.py
```

一条命令完成：清洗去重 → 相对打标 → 时间切分（锁死测试集）→ 三档阶梯评测 → 5 折 GroupKFold 稳定性 → 分组审计 → 误判归因 → 20 条盲测凭证模板，输出 `results/metrics_summary.json` 与全部结果表，与 `MODEL_CARD.md` / `评测与审计报告.pdf` 数字完全一致。随机种子 `42`。

如需重新采集原始数据（会覆盖 `data/zhilian_raw.jsonl`）：

```bash
C:\Users\30214\AppData\Local\Programs\Python\Python312\python.exe scripts/collect_zhilian.py --out data/zhilian_raw.jsonl --max-pages 6
```

如需重新生成报告 PDF、汇报 PPT 与盲测凭证 Excel（含图表）：

```bash
C:\Users\30214\AppData\Local\Programs\Python\Python312\python.exe scripts/make_charts.py
C:\Users\30214\AppData\Local\Programs\Python\Python312\python.exe scripts/make_deliverables.py
C:\Users\30214\AppData\Local\Programs\Python\Python312\python.exe scripts/make_portfolio.py
C:\Users\30214\AppData\Local\Programs\Python\Python312\python.exe scripts/make_ppt.py
C:\Users\30214\AppData\Local\Programs\Python\Python312\python.exe scripts/make_excel.py
C:\Users\30214\AppData\Local\Programs\Python\Python312\python.exe scripts/make_data_excel.py
```

三张 Excel 的分工（都可直接双击打开）：

- `第13组_最终数据_600条.xlsx`：**600 条最终数据表** —— 一行一条岗位，600 行 × 33 列（取发布时间最新的 600 条；正例 158 / 负例 442）。
- `第13组_最终数据_2497条.xlsx`：**最终有效数据表（全量）** —— 一行一条岗位，2497 行 × 33 列（正例 724 / 负例 1773）。
- `第13组_全量数据总表.xlsx`：**指标汇总表** —— 8 个 sheet 汇总清洗口径、三档阶梯、分组审计、误判归因、20 条盲测等。

单条岗位预测演示（进阶加分项）：

```bash
C:\Users\30214\AppData\Local\Programs\Python\Python312\python.exe scripts/predict.py --title "新媒体运营经理" --education 本科 --exp "3-5年" --city 北京 --jd "负责团队管理与内容策略，统筹短视频投放与增长"
```

公开作品集页面：`portfolio.html`（单文件静态网页，双击即可打开，含真实图表与 20 条匿名样本交互演示，可作为选做演示链接）。

网页版分类器：双击 `启动网页版分类器.bat`（后台起本地服务 `scripts/web_app.py`，只监听 127.0.0.1，不会上传任何数据），浏览器打开 `http://127.0.0.1:8765` 即可在表单里填岗位名/经验/城市/JD 做单条预测。

---

## 核心结果速览（锁死测试集 625 条，正例 166 条）

| 方案档位 | Precision | Recall | Macro-F1 | 命中(TP/正例) |
| --- | :---: | :---: | :---: | :---: |
| 最笨基线（多数类） | 0.0000 | 0.0000 | 0.4234 | 0/166 |
| 简单规则（经验≥3年且本科以上） | 0.3474 | 0.1988 | 0.5279 | 33/166 |
| 仅上下文基线 | 0.3608 | 0.6325 | 0.5740 | 105/166 |
| **上下文 + 文本（最终）** | **0.3763** | **0.6506** | **0.5897** | **108/166** |

- 有效样本：**2497 条**（清洗去重后最终数据），正例 724 / 负例 1773。
- 切分：开发集 1872 条 / 锁死测试集 625 条（按发布时间，切分日 2026-12-04）。
- 最终混淆矩阵 `[[280, 179], [58, 108]]`；5 折 GroupKFold Macro-F1 = 0.6254 ± 0.0230。
- 详细口径、字段时间点与分组审计见 `DATA_CARD.md`、`MODEL_CARD.md`、`评测与审计报告.pdf`。

---

## 目录结构

```
assignment-classifier/
├── DATA_CARD.md / MODEL_CARD.md # 数据集说明卡 + 模型说明卡（研究包）
├── README.md                    # 本文件（一键复现命令）
├── REFORMS自查清单-已勾选.md     # 10 项提交前自查佐证
├── COLLABORATION.md             # 小组协作分工与流程说明
├── portfolio.html               # 公开作品集静态网页（选做演示）
├── 评测与审计报告.pdf            # 提交内容 2
├── 12月31日汇报演示文稿.pptx     # 提交内容 3
├── 第13组_最终数据_600条.xlsx    # 600 条最终数据表（最新 600 条，一行一条岗位）
├── 第13组_最终数据_2497条.xlsx   # 最终有效数据表：2497 行 × 33 列（一行一条岗位）
├── 第13组_全量数据总表.xlsx      # 指标汇总表：8 个 sheet（清洗/阶梯/审计/盲测…）
├── 分类器网页版.html             # 网页版分类器前端（配合 启动网页版分类器.bat）
├── 启动网页版分类器.bat          # 启动本地网页服务
├── 双击运行分类器.bat            # 命令行版启动器
├── 第13组_智联新媒体运营_分类器建模与评测.zip  # 提交压缩包
├── scripts/
│   ├── collect_zhilian.py       # 智联公开岗位采集（可复现）
│   ├── run_eval.py              # 一键评测主脚本
│   ├── predict.py               # 单条岗位预测演示（命令行）
│   ├── web_app.py               # 本地网页版分类器服务（127.0.0.1）
│   ├── make_charts.py           # 评测图表生成
│   ├── make_deliverables.py     # 报告/PPT/盲测凭证生成
│   ├── make_portfolio.py        # 作品集网页生成
│   ├── make_ppt.py              # 汇报 PPT 视觉化生成（读取真实指标）
│   ├── make_excel.py            # 生成 第13组_全量数据总表.xlsx（指标汇总）
│   ├── make_data_excel.py       # 生成 第13组_最终数据_2497条.xlsx（有效数据表）
│   ├── make_data600_excel.py    # 生成 第13组_最终数据_600条.xlsx（最新 600 条）
│   └── pack_submission.py       # 提交包打包
├── data/
│   ├── zhilian_raw.jsonl        # 原始采集（含公开溯源链接，无个人隐私）
│   └── analysis_table.csv       # 脱敏后的分析表（公开版）
└── results/
    ├── metrics_summary.json     # 全量核心指标（报告数字来源）
    ├── ladder_comparison.csv    # 三档对照
    ├── group_audit.csv          # 分组误差审计
    ├── error_cases_review.csv   # 误判归因（含具体条数与溯源）
    ├── data_spot_check.md       # 数据抽检记录
    ├── blind_test_20_template.csv    # 20条匿名盲测样本
    ├── blind_test_20_filled.csv      # 2 人填写后的盲测结果
    ├── blind_test_20_凭证表.xlsx     # 真人盲测填写凭证（含计时栏）
    ├── figures/                 # 三张评测可视化图
    └── blind_evidence/          # 计时截图/表单原始凭证（A/B 各 2 张 + 两份打分表）
```

---

## 提交前必填 / 必做清单（诚实留空，绝不伪造）

1. **组号与成员信息**：✅ 已填实（第 13 组｜妥小艳 P251012406｜祖丽伊曼.克然木 P251012422）。
2. **20 条真人盲测凭证**（评分 25 分的关键项）：
   - 打开 `results/blind_test_20_凭证表.xlsx`，按「填写指引」由 2 人各自独立盲判并记录秒表耗时；
   - 保留计时截图/表单放入 `results/blind_evidence/`；
   - 另存为 `results/blind_test_20_filled.csv` 后运行 `python scripts/make_deliverables.py`，报告将自动汇总准确率、耗时与至少 1 例盲信偏差/人工纠偏案例。
3. **GitHub 协作留痕**（评分 25 分）：
   - 把本目录推送到小组 GitHub 仓库（勿传代码到微信群）；
   - 每位成员名下 ≥1 个真实提交或 PR（关联真实 Issue，对应本人承担的数据/建模/审计/盲测工作）；
   - 2 人互审对方 PR，每人 ≥1 条围绕数据质量、切分、指标或公平性的实质意见；
   - 12 月 31 日课堂记录修改意见后，于 2027-01-01 18:00 前通过修订 PR 合入终版。
4. **压缩包命名**：`组号_项目简称_分类器建模与评测.zip`，上传学习通，并填报 GitHub 仓库链接与答辩后修订 PR 链接。
5. **脱敏复核**：推送前确认不含 API Key、Cookie、账号密码、个人隐私及 `.venv`、`node_modules`、本地模型权重等大体积目录（当前仓库已排除）。

---

## 学习通文本模板（可直接复制填报，方括号待补）

```
组号与全部成员姓名：第 13 组｜妥小艳 P251012406（数据/标签/审计）｜祖丽伊曼.克然木 P251012422（建模/盲测/交付）
项目名称与对标岗位：智联「新媒体运营」岗位相对高薪识别分类器｜新媒体运营｜招聘启事来源 https://www.zhaopin.com/jobdetail/CC467401730J40913165809.htm
分析单元与有效样本总数：1 条智联新媒体运营岗位族全职在招岗位｜2497 条（清洗去重后）
切分方式：按发布时间时间切分（开发 1872 / 锁死测试 625，切分日 2026-12-04）
最笨基线 Macro-F1 / 最终方案 Macro-F1：0.4234 / 0.5897（测试集 625 条；最终命中 108/166 正例，混淆矩阵 [[280,179],[58,108]]）
分组审计维度与20条盲测核心发现：城市体量+经验档（非一线误报率 0.4331 高于一线 0.3366）；20 条盲测中纯人工 16/20 对（80%），看模型建议后重判 19/20 对（95%），3 条改判经核对均与标准答案一致，平均耗时基本持平（9.6s→9.4s）
GitHub 仓库链接（含选做演示链接）：https://github.com/txytxy2007/bigdata-ai-classifier-team （作品集演示见仓库内 portfolio.html）
答辩后修订 PR 链接（12月31日后补填）：[答辩后补填]
```
