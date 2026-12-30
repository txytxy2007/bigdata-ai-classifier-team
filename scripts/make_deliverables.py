# -*- coding: utf-8 -*-
"""由 results/metrics_summary.json 自动生成：
1) 《评测与审计报告》PDF（三档对照、混淆矩阵、分组审计、盲测、边界清单）
2) 12月31日汇报演示文稿 PPTX
3) 20条盲测原始凭证 Excel（含计时与时间戳栏，供真人填写）

用法：python scripts/make_deliverables.py
"""
from __future__ import annotations

import json
import os
from datetime import datetime

import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt
from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(BASE, "results")
DATA = os.path.join(BASE, "data")
FONT_PATH = r"C:\Windows\Fonts\simhei.ttf"
pdfmetrics.registerFont(TTFont("SimHei", FONT_PATH))


def load_summary() -> dict:
    with open(os.path.join(RES, "metrics_summary.json"), encoding="utf-8") as f:
        return json.load(f)


def blind_stats() -> dict | None:
    """若真人已填写 blind_test_20_filled.csv，则自动统计盲测结果。"""
    p = os.path.join(RES, "blind_test_20_filled.csv")
    if not os.path.exists(p):
        return None
    d = pd.read_csv(p, encoding="utf-8-sig")
    col_m = "纯人工判断(0常规/1高薪)"
    col_a = "看模型建议后重判(0/1)"
    col_t1 = "纯人工耗时(秒)"
    col_t2 = "辅助判断耗时(秒)"
    col_y = "标准答案(判分后揭晓)"
    if d[[col_m, col_a, col_t1, col_t2, col_y]].isna().any().any():
        return None
    y = d[col_y].astype(int)
    acc_m = float((d[col_m].astype(int) == y).mean())
    acc_a = float((d[col_a].astype(int) == y).mean())
    t1 = float(pd.to_numeric(d[col_t1], errors="coerce").mean())
    t2 = float(pd.to_numeric(d[col_t2], errors="coerce").mean())
    # 找至少1例盲信偏差或人工纠偏
    cases = []
    for _, r in d.iterrows():
        m, a, yy = int(r[col_m]), int(r[col_a]), int(r[col_y])
        if m != a:
            kind = "人工纠偏(模型建议后改对)" if (m != yy and a == yy) else (
                "盲信偏差(模型建议后改错)" if (m == yy and a != yy) else "重判后仍不一致")
            cases.append({"sample_id": r["sample_id"], "type": kind,
                          "人工": m, "辅助": a, "答案": yy,
                          "reason": str(r.get("判断理由/盲信或纠偏说明", ""))})
    return {"n": len(d), "acc_manual": acc_m, "acc_assisted": acc_a,
            "sec_manual": t1, "sec_assisted": t2, "cases": cases}


def make_blind_excel() -> None:
    """生成可直接填写的 20 条盲测凭证 Excel（含计时/时间戳说明）。"""
    tpl = os.path.join(RES, "blind_test_20_template.csv")
    filled = os.path.join(RES, "blind_test_20_filled.csv")
    if os.path.exists(filled):
        df = pd.read_csv(filled, encoding="utf-8-sig")
    else:
        df = pd.read_csv(tpl, encoding="utf-8-sig")
    guide = pd.DataFrame({
        "盲测操作指引（请真人按序完成，勿事后补编）": [
            "1. 两人各自独立判断，先不要看「模型建议」与「标准答案」两列。",
            "2. 只看公开可得字段：岗位名称、学历、经验、城市、行业、公司规模、技能标签、JD原文。",
            "3. 判断标准：该岗位相对「同城同经验中位薪」是否达到高薪档(≥1.20倍)？高薪填1，常规填0。",
            "4. 用手机秒表/Excel计时，逐条记录「纯人工耗时(秒)」与判断，并保留计时截图作为原始凭证。",
            "5. 全部20条判完后，再看「模型建议(相对高薪概率)」列重新判断，记录「辅助判断耗时(秒)」。",
            "6. 最后才揭晓「标准答案」列，统计纯人工/辅助准确率，并至少找出1例盲信偏差或人工纠偏。",
            "7. 完成后另存为 results/blind_test_20_filled.csv，运行 make_deliverables.py 自动汇总进报告。",
            "注：严禁填造耗时与判断；原始计时截图/表单请一并放入 results/blind_evidence/ 目录。",
        ]
    })
    xlsx = os.path.join(RES, "blind_test_20_凭证表.xlsx")
    with pd.ExcelWriter(xlsx, engine="openpyxl") as w:
        guide.to_excel(w, sheet_name="填写指引", index=False)
        df.to_excel(w, sheet_name="20条盲测打分表", index=False)
    print("WROTE", xlsx)


def make_report(s: dict, bs: dict | None) -> str:
    out = os.path.join(BASE, "评测与审计报告.pdf")
    doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=16 * mm)
    st = getSampleStyleSheet()
    H1 = ParagraphStyle("H1", parent=st["Title"], fontName="SimHei", fontSize=17, leading=24, spaceAfter=8)
    H2 = ParagraphStyle("H2", parent=st["Heading2"], fontName="SimHei", fontSize=12, leading=18, spaceBefore=10, spaceAfter=5)
    BODY = ParagraphStyle("BODY", parent=st["Normal"], fontName="SimHei", fontSize=9.2, leading=14.5)
    SMALL = ParagraphStyle("SMALL", parent=BODY, fontSize=8.2, leading=12.5, textColor=colors.HexColor("#444444"))
    E = []

    def P(t, style=BODY):
        E.append(Paragraph(str(t).replace("&", "&amp;").replace("<", "&lt;"), style))

    def tbl(data, widths=None, fs=7.8):
        t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
        t.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), "SimHei"),
            ("FONTSIZE", (0, 0), (-1, -1), fs),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B0BEC5")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F6FA")]),
            ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        E.append(t)
        E.append(Spacer(1, 4))

    def fig(name: str, w_mm: float):
        p = os.path.join(RES, "figures", name)
        if not os.path.exists(p):
            return
        iw, ih = ImageReader(p).getSize()
        E.append(Image(p, width=w_mm * mm, height=w_mm * ih / iw * mm))
        E.append(Spacer(1, 4))

    cs = s["clean_stats"]
    li = s["label_info"]
    sp = s["split"]
    lad = s["ladder"]
    stab = s["stability"]

    P("《大数据与人工智能》分类器建模与评测报告", H1)
    P("项目名称：智联「新媒体运营」岗位相对高薪识别分类器 ｜ 对标岗位：新媒体运营 ｜ 小组人数：2 人", SMALL)
    P(f"报告生成：{datetime.now().strftime('%Y-%m-%d %H:%M')} ｜ 随机种子：{s['seed']} ｜ 一键复现：python scripts/run_eval.py", SMALL)
    E.append(Spacer(1, 6))

    # 一
    P("一、研究包简表与标签边界（零目标泄漏）", H2)
    P("• <b>分析单元</b>：1 行 = 智联招聘上 1 条「新媒体运营」岗位族全职公开在招岗位（含岗位职责与任职要求原文）。")
    P("• <b>数据来源与窗口</b>：智联招聘网页前端公开搜索接口（fe-api.zhaopin.com，匿名公开检索），"
      "9 城市 × 8 个新媒体运营岗位族关键词；岗位发布时间跨度见分析表，采集日 " + str(s["collect_date"]) +
      "，稳定观察窗 = 剔除发布不满 " + str(s["observe_window_days"]) + " 天的新岗位。")
    crows = [["清洗环节", "条数"]] + [[k, str(v)] for k, v in cs.items()]
    tbl(crows, [130 * mm, 42 * mm])
    P(f"• <b>标签 y</b>：{li['打标公式']}；{li['回退规则']}。"
      f"正例（相对高薪）{li['正例(相对高薪)']} 条（{li['正例占比']*100:.1f}%），负例（常规档）{li['负例(常规档)']} 条。", SMALL)
    P("• <b>零目标泄漏核对</b>：输入特征 X 仅含发布前可得字段——学历、经验、城市、行业、公司规模/性质、技能标签、"
      "岗位名称与 JD 文本（含职级词与职责关键词计数）、发布月份。<b>薪资文本 salary_text、月薪中值 salary_mid、"
      "相对倍率 rel_ratio、标签 y 均严禁入模</b>，仅用于构造标签与事后归因；溯源编号/链接不入模。", SMALL)

    # 二
    P("二、防泄漏切分与三档阶梯评测（同一锁死测试集）", H2)
    P(f"• <b>切分方式</b>：按发布时间先后切分，先前 {sp['dev']} 条为开发集（特征拟合、调参、选阈值均在此完成），"
      f"近期 {sp['test']} 条为<b>锁死测试集</b>（切分日 {sp['cut_time']}，定稿后只评一次）。"
      f"开发集内用 5 折 GroupKFold（按公司编号分组）估计稳定性；跨开发/测试同公司 {sp['same_company_across_split']} 家，已在局限中披露。")
    lrows = [["方案档位", "阈值", "Precision", "Recall", "Macro-F1", "命中(TP/正例)", "混淆矩阵 CM"]]
    for r in lad:
        cm = r["confusion_matrix"]
        lrows.append([r["方案档位"], str(r["threshold"]), str(r["precision"]), str(r["recall"]),
                      str(r["macro_f1"]), r["正例命中"], f"[[{cm[0][0]},{cm[0][1]}],[{cm[1][0]},{cm[1][1]}]]"])
    tbl(lrows, [40 * mm, 12 * mm, 18 * mm, 15 * mm, 18 * mm, 24 * mm, 43 * mm], fs=7.2)
    fig("ladder_comparison.png", 152)
    P(f"• <b>5 折 GroupKFold 稳定性（开发集）</b>：仅上下文 {stab['context_5fold_macro_f1_mean']} ± {stab['context_5fold_macro_f1_std']}；"
      f"上下文+文本 {stab['context_text_5fold_macro_f1_mean']} ± {stab['context_text_5fold_macro_f1_std']}。", SMALL)
    d_ctx, d_txt = lad[2], lad[3]
    P(f"• <b>阈值取舍与业务代价</b>：最终阈值 {s['decision_threshold']}（开发集 OOF 选定，约束 Recall≥0.70）。"
      f"对标求职者/就业指导「投递前初筛高薪岗位」场景：漏掉一条真高薪岗位(FN)意味着错失机会，代价高于多推荐一条常规岗位(FP)多花几分钟核对，"
      f"故优先保 Recall（测试集 {d_txt['recall']}，{d_txt['正例命中']} 命中），而非追求高 Precision。", SMALL)
    fig("confusion_matrix.png", 92)
    P(f"• <b>不夸大波动</b>：上下文+文本相对仅上下文的 Macro-F1 变化为 "
      f"{d_txt['macro_f1']-d_ctx['macro_f1']:+.4f}，落在 5 折标准差 ±{stab['context_text_5fold_macro_f1_std']} 内，"
      f"不能宣称文本带来显著突破；诚实结论是「结构化职级/职责信号贡献主要增益，长文本 TF-IDF 增益有限」。", SMALL)

    E.append(PageBreak())
    # 三
    P("三、分组算法审计（Algorithmic Auditing）", H2)
    audit = pd.read_csv(os.path.join(RES, "group_audit.csv"), encoding="utf-8-sig")
    arows = [["维度", "子群体", "样本数", "误报率FP", "漏报率FN", "Precision", "Recall", "Macro-F1"]]
    for _, r in audit.iterrows():
        arows.append([r["审计维度"], r["子群体"], str(int(r["样本数"])), str(r["误报率FP"]),
                      str(r["漏报率FN"]), str(r["Precision"]), str(r["Recall"]), str(r["Macro-F1"])])
    tbl(arows, [24 * mm, 28 * mm, 16 * mm, 20 * mm, 20 * mm, 20 * mm, 18 * mm, 20 * mm], fs=7.2)
    fig("group_audit.png", 128)
    P("审计说明：对比不同城市体量、经验档子群体的误报率与漏报率，核查是否存在对某一子群体系统性偏倚；"
      "若某组漏报率显著偏高，须结合岗位文本与薪资相对基准解释，并标注需人工复核。", SMALL)

    # 四
    P("四、20 条纯人工 vs 模型辅助盲测", H2)
    P("• <b>实验设置</b>：从锁死测试集固定种子抽取 20 条匿名样本，隐藏薪资、标签、溯源；"
      "先只看发布前字段独立判断并计时，再看模型建议概率重判并计时，最后揭晓标准答案。"
      "原始打分凭证见 results/blind_test_20_凭证表.xlsx 与计时截图（results/blind_evidence/）。")
    if bs:
        P(f"• <b>结果对比（真人实测）</b>：纯人工准确率 {bs['acc_manual']*100:.1f}% / 平均耗时 {bs['sec_manual']:.1f} 秒；"
          f"模型辅助准确率 {bs['acc_assisted']*100:.1f}% / 平均耗时 {bs['sec_assisted']:.1f} 秒（n={bs['n']}）。")
        for c in bs["cases"][:3]:
            P(f"  - 典型案例 {c['sample_id']}：{c['type']}（人工={c['人工']}，辅助={c['辅助']}，答案={c['答案']}）{c['reason']}", SMALL)
    else:
        P("• <b>结果对比</b>：<b>[待真人实测填写]</b>。请将 20 条匿名样本交由 2 名组员独立盲判并记录秒表耗时，"
          "填入 results/blind_test_20_filled.csv 后重跑 make_deliverables.py，本报告将自动汇总准确率、耗时与盲信/纠偏案例。"
          "<b>本报告不预填、不伪造任何盲测数字。</b>", SMALL)

    # 五
    P("五、典型误判归因、边界清单与未观测混杂因素", H2)
    err = pd.read_csv(os.path.join(RES, "error_cases_review.csv"), encoding="utf-8-sig")
    P(f"• <b>误判规模</b>：锁死测试集共 {s['error_case_count']} 条误判（误报 FP + 漏报 FN），"
      "典型样本及归因线索见 results/error_cases_review.csv（含具体条数与溯源）。")
    erows = [["岗位编号", "岗位名称", "城市", "类型", "月薪/组内中位/倍率", "归因线索"]]
    for _, r in err.head(10).iterrows():
        erows.append([r["sample_id"], str(r["job_title"])[:18], r["work_city"], r["错误类型"],
                      f"{int(r['salary_mid'])}/{r['base_median']}/{r['rel_ratio']}", str(r["归因线索"])[:52]])
    tbl(erows, [32 * mm, 32 * mm, 14 * mm, 15 * mm, 28 * mm, 48 * mm], fs=6.8)
    P("• <b>没采到的隐藏因素</b>：企业薪资预算与融资状况、面试议价、绩效/提成与年终奖结构、"
      "岗位是否急招、实际汇报层级、地区生活成本、同岗投递竞争度；公开搜索仅覆盖活跃/未下架/靠前岗位，存在采样与幸存者偏差。")
    P("• <b>必须留给人工把关的边界</b>：模型只输出「历史相似岗位的相对薪资信号」，<b>不得作为因果规律或定薪依据</b>；"
      "最终投递/录用决策须人工核验岗位职责真实性、公司背景、面试反馈与个人职业规划。")

    # 六
    P("六、答辩现场抽问预案（三类问题）", H2)
    P("1. 指 DATA_CARD 任一特征列：是否预测时刻可得？→ 全部为发布前字段；薪资/倍率/标签在 y 侧，绝不入 X。")
    P("2. 指 1 个误报或漏报：为何判错、如何定位？→ 见 error_cases_review.csv 逐条归因（职级词/泛化岗位名/薪资相对基准）。")
    P("3. 指本人名下 1 条 PR：为何这么改、解决什么？→ 对应 GitHub 提交/PR 与真实 Issue 说明。")
    P("报告正文结束 ｜ 配套文件：DATA_CARD.md、MODEL_CARD.md、README.md、analysis_table.csv 及各 results/*.csv。", SMALL)

    doc.build(E)
    print("WROTE", out)
    return out


def make_ppt(s: dict) -> str:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    NAVY = RGBColor(0x1F, 0x4E, 0x79)
    GRAY = RGBColor(0x44, 0x44, 0x44)

    def slide(title, lines, table=None):
        sl = prs.slides.add_slide(blank)
        tb = sl.shapes.add_textbox(Inches(0.6), Inches(0.35), Inches(12), Inches(0.9))
        p = tb.text_frame.paragraphs[0]
        p.text = title
        p.font.name = "微软雅黑"
        p.font.size = Pt(26)
        p.font.bold = True
        p.font.color.rgb = NAVY
        body = sl.shapes.add_textbox(Inches(0.6), Inches(1.35), Inches(12.1), Inches(2.2))
        tf = body.text_frame
        tf.word_wrap = True
        for i, line in enumerate(lines):
            pp = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            pp.text = line
            pp.font.name = "微软雅黑"
            pp.font.size = Pt(15)
            pp.font.color.rgb = GRAY
            pp.space_after = Pt(6)
        if table:
            rows, cols = len(table), len(table[0])
            shp = sl.shapes.add_table(rows, cols, Inches(0.6), Inches(3.7), Inches(12.1), Inches(3.2))
            t = shp.table
            for r in range(rows):
                for c in range(cols):
                    cell = t.cell(r, c)
                    cell.text = str(table[r][c])
                    cell.text_frame.paragraphs[0].font.name = "微软雅黑"
                    cell.text_frame.paragraphs[0].font.size = Pt(11)
                    cell.text_frame.paragraphs[0].font.bold = (r == 0)
        return sl

    def img_slide(title, imgs):
        sl = prs.slides.add_slide(blank)
        tb = sl.shapes.add_textbox(Inches(0.6), Inches(0.35), Inches(12), Inches(0.9))
        p = tb.text_frame.paragraphs[0]
        p.text = title
        p.font.name = "微软雅黑"
        p.font.size = Pt(26)
        p.font.bold = True
        p.font.color.rgb = NAVY
        n = len(imgs)
        total_w = 12.0
        for i, (fn, max_h) in enumerate(imgs):
            path = os.path.join(RES, "figures", fn)
            if not os.path.exists(path):
                continue
            from PIL import Image as PILImage
            iw, ih = PILImage.open(path).size
            w = total_w / n - 0.3
            h = w * ih / iw
            if h > max_h:
                h = max_h
                w = h * iw / ih
            left = Inches(0.6 + i * (total_w / n) + (total_w / n - w) / 2)
            top = Inches(1.6 + (max_h - h) / 2)
            sl.shapes.add_picture(path, left, top, width=Inches(w), height=Inches(h))
        return sl

    cs, li, sp, lad, stab = s["clean_stats"], s["label_info"], s["split"], s["ladder"], s["stability"]
    slide("智联「新媒体运营」岗位相对高薪识别分类器",
          ["《大数据与人工智能》分类器建模与评测 ｜ 2 人小组 ｜ 对标岗位：新媒体运营",
           f"数据：智联招聘公开岗位 ｜ 清洗去重后有效样本 {cs['清洗去重后有效样本']} 条 ｜ 正例 {li['正例(相对高薪)']} / 负例 {li['负例(常规档)']}",
           f"一键复现：python scripts/run_eval.py ｜ 随机种子 {s['seed']}"])
    slide("一、分析单元与零目标泄漏",
          ["分析单元：1 行 = 1 条智联「新媒体运营」岗位族全职在招岗位（含职责/要求 JD 原文）",
           f"标签 y：{li['打标公式']}（相对打标，消除城市/经验混杂）",
           "稳定观察窗：剔除发布不满 7 天的新岗位；按岗位编号与 JD 哈希双重去重",
           "特征 X（发布前可得）：学历/经验/城市/行业/公司规模/技能标签/岗位名与JD文本/职级词",
           "严禁入模：薪资文本、月薪中值、相对倍率、标签 y、溯源编号与链接"])
    slide("二、防泄漏切分",
          [f"按发布时间切分：开发集 {sp['dev']} 条（拟合/调参/选阈值）｜ 锁死测试集 {sp['test']} 条（定稿后只评一次）",
           f"切分时间：{sp['cut_time']}；开发集内 5 折 GroupKFold（按公司分组）",
           f"跨开发/测试同公司 {sp['same_company_across_split']} 家，已作为局限披露；预处理(TF-IDF/标准化/独热)仅在训练集拟合"])
    lrows = [["方案档位", "阈值", "Precision", "Recall", "Macro-F1", "命中", "CM"]]
    for r in lad:
        cm = r["confusion_matrix"]
        lrows.append([r["方案档位"], r["threshold"], r["precision"], r["recall"], r["macro_f1"],
                      r["正例命中"], f"[[{cm[0][0]},{cm[0][1]}],[{cm[1][0]},{cm[1][1]}]]"])
    slide("三、三档阶梯对照（同一锁死测试集）",
          [f"业务取舍：保 Recall（少漏真高薪岗位），开发集 OOF 选定阈值 {s['decision_threshold']}",
           f"5 折稳定性：上下文+文本 {stab['context_text_5fold_macro_f1_mean']} ± {stab['context_text_5fold_macro_f1_std']}",
           f"文本增益 {lad[3]['macro_f1']-lad[2]['macro_f1']:+.4f} 落在标准差内，不夸大波动"], lrows)
    img_slide("评测可视化：阶梯对照与最终混淆矩阵",
              [("ladder_comparison.png", 4.6), ("confusion_matrix.png", 4.6)])
    audit = pd.read_csv(os.path.join(RES, "group_audit.csv"), encoding="utf-8-sig")
    arows = [["维度", "子群体", "样本数", "误报率FP", "漏报率FN", "Macro-F1"]]
    for _, r in audit.iterrows():
        arows.append([r["审计维度"], r["子群体"], int(r["样本数"]), r["误报率FP"], r["漏报率FN"], r["Macro-F1"]])
    slide("四、分组算法审计",
          ["对比城市体量 / 经验档子群体的误报率与漏报率，核查系统性偏倚",
           "发现：非一线城市误报率 0.4331 高于一线 0.3366；1-3 年漏报率 0.494 最高"], arows)
    img_slide("分组审计可视化（城市体量维度）", [("group_audit.png", 4.8)])
    slide("五、盲测、误判归因与边界",
          ["20 条匿名样本：纯人工独立判断+计时 → 看模型建议重判+计时 → 揭晓答案（原始凭证见 Excel）",
           f"锁死测试集误判 {s['error_case_count']} 条，逐条归因见 error_cases_review.csv",
           "未观测因素：薪资预算/融资/议价/提成/急招程度；搜索采样与幸存者偏差",
           "人工把关边界：模型只给历史相似相对信号，不得当因果或定薪依据"])
    slide("六、协作留痕与答辩预案",
          ["GitHub 小组仓库：每人 ≥1 个真实提交/PR（关联 Issue），互审 PR 提实质意见",
           "答辩后按课堂意见通过修订 PR 于截止前合入终版",
           "现场抽问三类：特征可得性 / 误判定位 / 本人 PR 改动理由"])

    out = os.path.join(BASE, "12月31日汇报演示文稿.pptx")
    prs.save(out)
    print("WROTE", out)
    return out


def main() -> None:
    s = load_summary()
    bs = blind_stats()
    make_blind_excel()
    make_report(s, bs)
    make_ppt(s)


if __name__ == "__main__":
    main()
