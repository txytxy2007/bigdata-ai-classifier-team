# 小组协作与分工指南（2 人组 · Classifier Assignment）

> 《大数据与人工智能》分类器建模与评测 ｜ 对标岗位：新媒体运营 ｜ 数据：智联招聘公开在招岗位（真实采集，零编造）
> 小组仓库：`git@github.com:txytxy2007/bigdata-ai-classifier-team.git`
> 关键时间：**2026-12-31（周四）08:40–10:20 课堂汇报**；**2027-01-01（周五）18:00 前答辩后修订 PR 合入终版**

---

## 一、先填真实信息（占位待补，绝不代填）

| 项目 | 成员 A | 成员 B |
| --- | --- | --- |
| 姓名 | 妥小艳 | 祖丽伊曼.克然木 |
| 学号 | P251012406 | P251012422 |
| GitHub 用户名 | `txytxy2007`（仓库所有者） | `yiman7711`（协作者，已接受邀请） |
| 组号 | **第 13 组** | 同左 |

> 成员信息已同步填入 `DATA_CARD.md`、`MODEL_CARD.md` 与 `README.md` 学习通模板；剩余 `[待填]` 仅属 20 条真人盲测实测结果，须由两人实测后据实填写。

---

## 二、两人分工（对照作业「必做四项」与评分 4×25 分）

### 成员 A —— 数据、标签与防泄漏 / 分组审计

| 作业项 | 具体负责内容 | 对应文件 | 建议认领 Issue |
| --- | --- | --- | --- |
| 必做四（协作留痕） | 建小组仓库、初始化目录、配置 `.gitignore` 脱敏 | 本仓库、`COLLABORATION.md` | #1 |
| 必做一（研究包） | 真实采集智联岗位、清洗去重、脱敏、观察窗、相对打标；填写 `DATA_CARD.md` 字段时间点表 | `scripts/collect_zhilian.py`、`data/`、`DATA_CARD.md` | #2 |
| 必做三（分组审计） | 城市体量/经验档误差审计、误判归因抽样核查 | `results/group_audit.csv`、`results/error_cases_review.csv` | #3 |

- **A 名下真实提交**：至少 1 个 commit，关联 #2 或 #3，改动落在 `data/`、`scripts/collect_zhilian.py`、`DATA_CARD.md`。

### 成员 B —— 建模、阶梯评测 / 盲测与交付物

| 作业项 | 具体负责内容 | 对应文件 | 建议认领 Issue |
| --- | --- | --- | --- |
| 必做二（防泄漏切分与三档对照） | 时间切分锁死测试集、三档阶梯评测、混淆矩阵、Precision/Recall/Macro-F1、阈值取舍、5 折 GroupKFold | `scripts/run_eval.py`、`results/metrics_summary.json`、`results/ladder_comparison.csv` | #4 |
| 必做一/三（模型卡与盲测） | 填写 `MODEL_CARD.md`；组织 20 条真人盲测、保存计时原始凭证、写边界清单 | `MODEL_CARD.md`、`results/blind_test_20_*`、`results/blind_evidence/` | #5 |
| 提交内容 | 生成《评测与审计报告》PDF、汇报 PPT、作品集网页与打包 | `scripts/make_*.py`、`评测与审计报告.pdf`、`12月31日汇报演示文稿.pptx`、`portfolio.html` | #5 |

- **B 名下真实提交**：至少 1 个 commit，关联 #4 或 #5，改动落在 `scripts/run_eval.py`、`MODEL_CARD.md`、`results/`、报告或 PPT。

### 两人共同完成

- **互审 PR**：A 审 B 的 PR、B 审 A 的 PR，**每人至少 1 条**围绕「数据质量 / 切分 / 指标 / 公平性」的实质意见（不是「LGTM」）。
- **20 条盲测**：两人各自独立盲判（先纯人工、再看模型建议重判），保留秒表计时截图/表单时间戳原始凭证。
- **12-31 答辩**：现场记下老师修改意见；**2027-01-01 18:00 前**通过修订 PR 合入终版。
- **学习通提交**：上传压缩包 `组号_智联新媒体运营_分类器建模与评测.zip`，文本框填报仓库链接与答辩后修订 PR 链接。

---

## 三、GitHub 协作流程（Issue → 分支 → Commit → PR → 互审 → 合并）

> 核心纪律：**每个人名下都要有「真实提交 + 关联真实 Issue + 被对方审过的 PR」**，绝不代签、绝不伪造盲测记录。

### 第 0 步：把成员 B 加为协作者（A 操作，一次性）

仓库页 → `Settings` → `Collaborators` → `Add people` → 输入 B 的 GitHub 用户名 → 邀请。B 接受后即可推送分支、开 PR、审 PR。

### 第 1 步：创建 5 个真实 Issue（网页操作，文案见第五节）

建议标题：
- `#1 初始化小组仓库与协作规范`
- `#2 智联真实数据采集、清洗脱敏与 DATA_CARD`
- `#3 分组误差审计与误判归因`
- `#4 防泄漏切分与三档阶梯评测`
- `#5 20 条真人盲测、MODEL_CARD 与交付物`

A 认领 #1/#2/#3，B 认领 #4/#5（在 Issue 右侧 `Assignees` 里分配）。

### 第 2 步：各自拉分支做真实改动并推送

**成员 A（示例）：**
```bash
git clone git@github.com:txytxy2007/bigdata-ai-classifier-team.git
cd bigdata-ai-classifier-team
git checkout -b feat/data-and-datacard
# 编辑 data/、scripts/collect_zhilian.py、DATA_CARD.md（填真实分工与数据说明）
git add DATA_CARD.md scripts/collect_zhilian.py
git commit -m "feat(data): 补全智联采集口径与 DATA_CARD 字段时间点，关联 #2"
git push -u origin feat/data-and-datacard
```

**成员 B（示例）：**
```bash
git clone git@github.com:txytxy2007/bigdata-ai-classifier-team.git
cd bigdata-ai-classifier-team
git checkout -b feat/model-blindtest
# 编辑 scripts/run_eval.py、MODEL_CARD.md、results/blind_test_20_filled.csv 等
git add MODEL_CARD.md scripts/run_eval.py results/
git commit -m "feat(model): 完成三档阶梯评测与20条真人盲测汇总，关联 #4 #5"
git push -u origin feat/model-blindtest
```

### 第 3 步：各自在网页点 `Compare & pull request` 开 PR

- PR 描述用仓库提供的模板（`.github/PULL_REQUEST_TEMPLATE.md`）。
- 正文写 `Closes #2` / `Closes #4` 关联真实 Issue。
- **互相不能合并自己的 PR**，交给对方审。

### 第 4 步：互审（评分关键，务必留实质意见）

对方 PR 页面 → `Files changed` → 逐行看改动 → 在具体代码/表格行上点 `+` 添加评论，例如：

- A 审 B 可提：「`run_eval.py` 中 TF-IDF 是否在训练集内 fit？请确认测试集没有参与词表构建，避免隐性泄漏」（对应切分/指标）
- B 审 A 可提：「`DATA_CARD.md` 里 `salary_mid` 获取时间应标注为『发布时（标签侧）』并确认未进 X 白名单」（对应数据质量/公平性）

审完点 `Approve` 或 `Request changes`，再由对方合并到 `main`。

### 第 5 步：答辩后修订 PR（12-31 之后）

12-31 课堂记下老师意见后，任一人从最新 `main` 拉分支 `fix/post-defense`，按意见修改 → 开 PR → 另一人复审 → **2027-01-01 18:00 前合并**，这个 PR 链接就是学习通要填的「答辩后修订 PR 链接」。

---

## 四、诚实红线（评分「注意事项」与现场抽问）

1. **严禁**虚构造假评测数字、伪造盲测记录、偷看测试集调参；数字一律由 `scripts/run_eval.py` 在真实数据上实算。
2. **20 条盲测必须真人实测**：先纯人工独立判断并计时，再看模型建议重判并计时，保留 Excel/秒表时间戳截图或手写拍照，放 `results/blind_evidence/`。
3. **严禁**把点赞/评论/转发/薪资等发布后或标签侧字段放进特征 `X`；现场会指着 `DATA_CARD` 任一列问「这一列在预测那一刻真的拿得到吗」。
4. **严禁**上传 API Key、Cookie、账号密码、个人隐私及 `.venv`、`node_modules`、模型权重等大体积目录。
5. 现场抽问三类：① 指 `DATA_CARD` 任一特征列问获取时间点；② 指 1 个误报/漏报问为何判错、如何定位；③ 指另一位同学名下 1 条 PR 问为什么这么改、相比初版解决了什么。

---

## 五、建议创建的 5 个 Issue 正文（可直接复制）

**#1 初始化小组仓库与协作规范**
> 建立小组 GitHub 仓库，配置 `.gitignore` 脱敏规则，编写 `COLLABORATION.md` 协作与分工指南。负责人：A。验收：仓库可克隆、协作文档完整、无敏感凭证。

**#2 智联真实数据采集、清洗脱敏与 DATA_CARD**
> 用 `scripts/collect_zhilian.py` 从智联前端公开接口采集「新媒体运营」岗位族真实岗位，清洗去重、剔除未满观察窗新岗位、相对打标，填实 `DATA_CARD.md`。负责人：A。验收：原始可溯源、零目标泄漏、有效样本 ≥600 条（实为 2497 条）。

**#3 分组误差审计与误判归因**
> 按城市体量/经验档做分组误差对比，抽查误报漏报归因，输出 `results/group_audit.csv` 与 `error_cases_review.csv`。负责人：A。验收：至少 1 个维度、20 条以上归因、如实披露偏差。

**#4 防泄漏切分与三档阶梯评测**
> 按发布时间切分并锁死测试集，在同测试集并列汇报最笨基线/仅上下文/上下文+文本，给出混淆矩阵、Precision/Recall/Macro-F1、阈值取舍与 5 折稳定性。负责人：B。验收：一键复现命令可复算报告数字。

**#5 20 条真人盲测、MODEL_CARD 与交付物**
> 组织 2 人独立盲测并保留原始计时凭证，填实 `MODEL_CARD.md` 与边界清单，生成报告 PDF、汇报 PPT、作品集网页与提交压缩包。负责人：B。验收：含 ≥1 例盲信偏差或人工纠偏、凭证可核验、压缩包命名合规。
