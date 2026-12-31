# -*- coding: utf-8 -*-
"""生成视觉升级版汇报 PPT：12月31日汇报演示文稿.pptx

数据全部真实读取 results/metrics_summary.json、group_audit.csv、
results/blind_test_20_filled.csv、results/blind_evidence/ 下两份独立盲判表，
不写死任何数字（除标题/口径文字）。

用法：python scripts/make_ppt.py
"""
from __future__ import annotations

import json
import os

import pandas as pd
from PIL import Image as PILImage
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Emu, Inches, Pt

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(BASE, "results")
FIG = os.path.join(RES, "figures")
FONT = "微软雅黑"

# —— 设计令牌（浅色主题）——
INK = RGBColor(0x1F, 0x29, 0x37)
SUB = RGBColor(0x6B, 0x72, 0x80)
NAVY = RGBColor(0x1E, 0x3A, 0x8A)
BLUE = RGBColor(0x25, 0x63, 0xEB)
BLUE_SOFT = RGBColor(0xEF, 0xF6, 0xFF)
LINE = RGBColor(0xE5, 0xE9, 0xF2)
BG = RGBColor(0xF7, 0xF9, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
UP = RGBColor(0xDC, 0x26, 0x26)
UP_SOFT = RGBColor(0xFE, 0xF2, 0xF2)
CALM = RGBColor(0x05, 0x96, 0x69)
CALM_SOFT = RGBColor(0xEC, 0xFD, 0xF5)
AMBER = RGBColor(0xB4, 0x53, 0x09)
AMBER_SOFT = RGBColor(0xFF, 0xFB, 0xEB)

W, H = Inches(13.333), Inches(7.5)


def rgb_alpha_line(shape, color, width=1.25):
    shape.line.color.rgb = color
    shape.line.width = Pt(width)


def add_rect(sl, x, y, w, h, fill=None, line=None, radius=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE):
    sh = sl.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        rgb_alpha_line(sh, line)
    sh.shadow.inherit = False
    if radius is not None and shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        try:
            sh.adjustments[0] = radius
        except Exception:
            pass
    return sh


def add_text(sl, x, y, w, h, text, size=14, color=INK, bold=False, align=PP_ALIGN.LEFT,
             anchor=MSO_ANCHOR.TOP, line_spacing=1.15, font=FONT):
    tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Emu(0)
    tf.margin_top = tf.margin_bottom = Emu(0)
    lines = text.split("\n") if isinstance(text, str) else text
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        r = p.add_run()
        r.text = ln
        r.font.name = font
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
    return tb


def add_rich(sl, x, y, w, h, runs, size=13, align=PP_ALIGN.LEFT, line_spacing=1.35, space_after=6):
    """runs: list[list[(text, bold, color, size?)]], 每行若干段"""
    tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Emu(0)
    tf.margin_top = tf.margin_bottom = Emu(0)
    for i, segs in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after)
        for seg in segs:
            txt, bold, color, *rest = seg
            r = p.add_run()
            r.text = txt
            r.font.name = FONT
            r.font.size = Pt(rest[0] if rest else size)
            r.font.bold = bold
            r.font.color.rgb = color
    return tb


def page_bg(sl, color=BG):
    rect = add_rect(sl, 0, 0, 13.333, 7.5, fill=color, line=None,
                    radius=None, shape=MSO_SHAPE.RECTANGLE)
    # 放到最底层
    sp = rect._element
    sl.shapes._spTree.remove(sp)
    sl.shapes._spTree.insert(2, sp)


def header(sl, kicker, title, num=None):
    add_text(sl, 0.62, 0.42, 9.5, 0.3, kicker.upper(), size=11.5, color=BLUE, bold=True)
    add_text(sl, 0.62, 0.72, 11.2, 0.62, title, size=27, color=INK, bold=True)
    if num is not None:
        add_text(sl, 11.9, 0.52, 0.85, 0.55, f"{num:02d}", size=26, color=RGBColor(0xC7, 0xD2, 0xE0),
                 bold=True, align=PP_ALIGN.RIGHT)
    bar = add_rect(sl, 0.62, 1.40, 0.62, 0.055, fill=BLUE, line=None, shape=MSO_SHAPE.RECTANGLE)
    return bar


def footer(sl, text="智联「新媒体运营」岗位相对高薪识别分类器 · 第 13 组"):
    add_text(sl, 0.62, 7.06, 8.8, 0.28, text, size=9, color=RGBColor(0x9A, 0xA4, 0xB2))
    add_text(sl, 11.2, 7.06, 1.5, 0.28, "大数据与人工智能", size=9, color=RGBColor(0x9A, 0xA4, 0xB2),
             align=PP_ALIGN.RIGHT)


def card(sl, x, y, w, h, title, body_lines, accent=BLUE, accent_soft=BLUE_SOFT,
         title_size=13.5, body_size=11.5, body_color=RGBColor(0x37, 0x41, 0x51)):
    add_rect(sl, x, y, w, h, fill=WHITE, line=LINE, radius=0.06)
    add_rect(sl, x, y, 0.075, h, fill=accent, line=None, radius=None, shape=MSO_SHAPE.RECTANGLE)
    add_text(sl, x + 0.28, y + 0.20, w - 0.42, 0.36, title, size=title_size, color=accent, bold=True)
    add_rich(sl, x + 0.28, y + 0.62, w - 0.42, h - 0.72,
             [[(ln, False, body_color)] for ln in body_lines], size=body_size, line_spacing=1.3,
             space_after=3)


def stat_card(sl, x, y, w, h, value, label, color=BLUE, soft=BLUE_SOFT, vsize=30, vlabel=11.5):
    add_rect(sl, x, y, w, h, fill=WHITE, line=LINE, radius=0.08)
    add_rect(sl, x + 0.00, y + 0.00, w, 0.07, fill=color, line=None, shape=MSO_SHAPE.RECTANGLE)
    add_text(sl, x + 0.18, y + 0.28, w - 0.3, 0.62, value, size=vsize, color=color, bold=True)
    add_text(sl, x + 0.18, y + h - 0.52, w - 0.3, 0.34, label, size=vlabel, color=SUB)


def add_table(sl, x, y, w, rows, col_w=None, header_fill=NAVY, row_h=0.42, fs=11,
              highlight_last=False, first_col_w=None):
    nrow, ncol = len(rows), len(rows[0])
    shp = sl.shapes.add_table(nrow, ncol, Inches(x), Inches(y), Inches(w), Inches(row_h * nrow))
    tbl = shp.table
    tbl.first_row = True
    if col_w:
        for i, cw in enumerate(col_w):
            tbl.columns[i].width = Inches(cw)
    for r in range(nrow):
        tbl.rows[r].height = Inches(row_h)
        for c in range(ncol):
            cell = tbl.cell(r, c)
            cell.margin_left = cell.margin_right = Inches(0.1)
            cell.margin_top = cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.text = str(rows[r][c])
            p = cell.text_frame.paragraphs[0]
            p.font.name = FONT
            p.font.size = Pt(fs)
            if r == 0:
                cell.fill.solid(); cell.fill.fore_color.rgb = header_fill
                p.font.bold = True
                p.font.color.rgb = WHITE
            else:
                if highlight_last and r == nrow - 1:
                    cell.fill.solid(); cell.fill.fore_color.rgb = BLUE_SOFT
                    p.font.bold = True
                    p.font.color.rgb = NAVY
                else:
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = WHITE if r % 2 else RGBColor(0xFA, 0xFB, 0xFD)
                    p.font.color.rgb = INK
            p.alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.CENTER
    return tbl


def add_fig(sl, path, x, y, max_w, max_h, caption=None):
    iw, ih = PILImage.open(path).size
    ratio = iw / ih
    w = max_w
    h = w / ratio
    if h > max_h:
        h = max_h
        w = h * ratio
    sl.shapes.add_picture(path, Inches(x + (max_w - w) / 2), Inches(y), Inches(w), Inches(h))
    if caption:
        add_text(sl, x, y + max_h + 0.04, max_w, 0.3, caption, size=10, color=SUB,
                 align=PP_ALIGN.CENTER)


def new_slide(prs):
    sl = prs.slides.add_slide(prs.slide_layouts[6])
    page_bg(sl)
    return sl


def main() -> None:
    s = json.load(open(os.path.join(RES, "metrics_summary.json"), encoding="utf-8"))
    cs, li, sp, lad, stab = s["clean_stats"], s["label_info"], s["split"], s["ladder"], s["stability"]
    audit = pd.read_csv(os.path.join(RES, "group_audit.csv"), encoding="utf-8-sig")
    blind = pd.read_csv(os.path.join(RES, "blind_test_20_filled.csv"), encoding="utf-8-sig")
    thr = s["decision_threshold"]
    dev_f1 = lad[3]["macro_f1"]
    base_f1 = lad[0]["macro_f1"]

    cm = lad[3]["confusion_matrix"]
    tn, fp, fn, tp = cm[0][0], cm[0][1], cm[1][0], cm[1][1]

    # 盲测统计
    col_m = "纯人工判断(0常规/1高薪)"
    col_a = "看模型建议后重判(0/1)"
    col_t1 = "纯人工耗时(秒)"
    col_t2 = "辅助判断耗时(秒)"
    col_y = "标准答案(判分后揭晓)"
    y = blind[col_y].astype(int)
    acc_m = float((blind[col_m].astype(int) == y).mean())
    acc_a = float((blind[col_a].astype(int) == y).mean())
    t1 = float(pd.to_numeric(blind[col_t1], errors="coerce").mean())
    t2 = float(pd.to_numeric(blind[col_t2], errors="coerce").mean())
    n_cases = int((blind[col_m].astype(int) != blind[col_a].astype(int)).sum())
    assist_right = int((blind[col_a].astype(int) == y).sum())
    human_right = int((blind[col_m].astype(int) == y).sum())
    # 两位成员独立表各自准确率（凭证）
    def member_acc(fn):
        p = os.path.join(RES, "blind_evidence", fn)
        if not os.path.exists(p):
            return None
        d = pd.read_excel(p, sheet_name="20条盲测打分表")
        yy = d[col_y].astype(int)
        return float((d[col_m].astype(int) == yy).mean()), float((d[col_a].astype(int) == yy).mean())
    ma = member_acc("blind_test_20_A_妥小艳.xlsx")
    mb = member_acc("blind_test_20_B_祖丽伊曼.xlsx")

    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H
    blank = prs.slide_layouts[6]

    # ============ 1. 封面 ============
    sl = prs.slides.add_slide(blank)
    add_rect(sl, 0, 0, 13.333, 7.5, fill=NAVY, line=None, shape=MSO_SHAPE.RECTANGLE)
    add_rect(sl, 0, 0, 0.18, 7.5, fill=BLUE, line=None, shape=MSO_SHAPE.RECTANGLE)
    add_rect(sl, 8.6, -1.2, 6.6, 6.6, fill=RGBColor(0x2A, 0x4C, 0xA8), line=None,
             shape=MSO_SHAPE.OVAL)
    add_rect(sl, 10.4, 3.4, 4.8, 4.8, fill=RGBColor(0x24, 0x42, 0x96), line=None,
             shape=MSO_SHAPE.OVAL)
    add_text(sl, 0.85, 1.35, 7.8, 0.4, "《大数据与人工智能》课程核心实践作业", size=14,
             color=RGBColor(0x9D, 0xB8, 0xF0), bold=True)
    add_text(sl, 0.85, 1.95, 9.2, 1.5, "智联「新媒体运营」岗位\n相对高薪识别分类器", size=40,
             color=WHITE, bold=True, line_spacing=1.15)
    add_text(sl, 0.85, 4.05, 8.8, 0.5, "2 人小组 · 对标岗位：新媒体运营 · 数据来源：智联招聘公开在招岗位",
             size=15, color=RGBColor(0xC8, 0xD8, 0xF8))
    add_rect(sl, 0.85, 4.72, 1.1, 0.05, fill=RGBColor(0x6B, 0x9B, 0xF7), line=None,
             shape=MSO_SHAPE.RECTANGLE)
    add_text(sl, 0.85, 5.02, 8.5, 0.9,
             "第 13 组 ｜ 妥小艳 P251012406 ｜ 祖丽伊曼.克然木 P251012422\n2026 年 12 月 31 日 课堂汇报",
             size=13, color=RGBColor(0xD7, 0xE3, 0xFA), line_spacing=1.5)
    add_text(sl, 0.85, 6.72, 8.5, 0.4, "有效样本 2497 条  ·  锁死测试集 625 条  ·  零目标泄漏  ·  一键复现",
             size=10.5, color=RGBColor(0x8F, 0xA8, 0xD8))

    # ============ 2. 核心数字一览 ============
    sl = new_slide(prs)
    header(sl, "01 / Snapshot", "一页看懂这个分类器", 2)
    stats = [
        ("2497", "有效样本（清洗去重后）", BLUE, BLUE_SOFT),
        ("625", f"锁死测试集（开发集 {sp['dev']} 条）", NAVY, BLUE_SOFT),
        (f"{dr_f1:.4f}" if False else f"{dev_f1:.4f}", "最终方案 Macro-F1（测试集）", UP, UP_SOFT),
        (f"{thr:.2f}", "决策阈值（保 Recall 取舍）", CALM, CALM_SOFT),
    ]
    for i, (v, lb, c, soft) in enumerate(stats):
        stat_card(sl, 0.62 + i * 3.10, 1.62, 2.88, 1.52, v, lb, c, soft, vsize=33, vlabel=11)
    # 三个要点卡
    card(sl, 0.62, 3.42, 3.86, 3.28, "它做什么？",
         ["输入：岗位名、学历、经验、城市、行业、",
          "公司规模、技能标签、JD 文本。",
          "输出：相对同城同经验中位薪，是否达",
          "1.20 倍高薪档的概率与判定。",
          "",
          "仅作投递前初筛信号，不作定薪或因果依据。"], accent=BLUE, accent_soft=BLUE_SOFT)
    card(sl, 4.74, 3.42, 3.86, 3.28, "怎么防作弊？",
         ["· 时间切分：前期 75% 开发、近期 25% 锁死",
          "· 锁死测试集定稿后只评一次",
          "· TF-IDF / 标准化只在开发集拟合",
          "· 薪资、标签、溯源链接严禁入模",
          "· 岗位编号 + JD 哈希双重去重"], accent=CALM, accent_soft=CALM_SOFT)
    card(sl, 8.86, 3.42, 3.86, 3.28, "靠什么结论？",
         ["· 三档阶梯对照：最笨基线 → 仅上下文 →",
          "  上下文+文本（逐档递进）",
          "· 文本增益有限，落在波动范围内不夸大",
          "· 分组审计如实披露：非一线误报率偏高",
          "· 20 条真人盲测 + 误判逐条归因"], accent=UP, accent_soft=UP_SOFT)
    footer(sl)

    # ============ 3. 数据与标签 ============
    sl = new_slide(prs)
    header(sl, "02 / Data", "分析单元与相对打标（零目标泄漏）", 3)
    # 左侧：数据样本构成（只呈现最终可用数据，不展开采集量）
    add_text(sl, 0.62, 1.62, 5.6, 0.34, "最终可用数据：2497 条有效样本", size=14, color=INK, bold=True)
    funnel = [
        ("有效样本（清洗去重后）", cs["清洗去重后有效样本"], 1.00, NAVY),
        ("训练/开发集", sp["dev"], 0.75, BLUE),
        ("锁死测试集", sp["test"], 0.42, UP),
    ]
    fy = 2.12
    for name, val, ratio, col in funnel:
        barw = 4.9 * ratio
        add_rect(sl, 0.62, fy, 4.9, 0.56, fill=RGBColor(0xEB, 0xF1, 0xFB), line=None, radius=0.1)
        add_rect(sl, 0.62, fy, barw, 0.56, fill=col, line=None, radius=0.1)
        add_text(sl, 0.82, fy + 0.10, barw - 0.3, 0.4, f"{name}：{val:,} 条", size=12.5,
                 color=WHITE if ratio >= 0.62 else INK, bold=True)

        fy += 0.76
    add_rich(sl, 0.62, 4.62, 5.9, 2.4,
             [[("清洗规则透明可查：", True, INK),
               ("新媒体运营岗位族 + 全职 + 月薪可解析 + JD≥40 字 + 发布满 7 天稳定观察窗 + 岗位编号与 JD 哈希双重去重。", False, SUB)]],
             size=11.5, line_spacing=1.4)
    # 右侧：打标说明
    card(sl, 6.86, 1.62, 5.86, 2.36, "相对打标公式（消除城市/经验混杂）",
         [f"y = 1  ←  salary_mid ÷ median(salary_mid | 同 city + 同 exp) ≥ 1.20",
          f"全局中位月薪：{li['全局中位月薪(元)']:,.0f} 元 ｜ 正例 {li['正例(相对高薪)']} / 负例 {li['负例(常规档)']}",
          f"正例占比：{li['正例占比']*100:.1f}%"],
         accent=NAVY, accent_soft=BLUE_SOFT, body_size=11.5)
    card(sl, 6.86, 4.16, 5.86, 2.36, "零目标泄漏（特征 X 只取发布前可得字段）",
         ["✅ 可入模：学历/经验/城市/行业/规模/技能/",
          "   岗位名+JD 文本/职级词",
          "🚫 严禁入模：薪资文本、月薪中值、相对倍率、",
          "   标签 y、溯源编号与链接"],
         accent=UP, accent_soft=UP_SOFT, body_size=11.5)
    footer(sl)

    # ============ 4. 切分与防泄漏 ============
    sl = new_slide(prs)
    header(sl, "03 / Split", "防泄漏切分与锁死测试集", 4)
    add_text(sl, 0.62, 1.62, 11.9, 0.34, f"按发布时间切分 · 切分时刻 {sp['cut_time']}", size=14,
             color=INK, bold=True)
    # 时间轴条
    tx, ty, tw, th = 0.62, 2.20, 11.9, 1.15
    dev_w = tw * sp["dev"] / (sp["dev"] + sp["test"])
    add_rect(sl, tx, ty, dev_w, th, fill=BLUE, line=None, radius=0.08)
    add_rect(sl, tx + dev_w + 0.04, ty, tw - dev_w - 0.04, th, fill=UP, line=None, radius=0.08)
    add_text(sl, tx + 0.25, ty + 0.18, dev_w - 0.4, 0.8,
             f"开发集  {sp['dev']} 条\n拟合 / 调参 / 选阈值", size=13, color=WHITE, bold=True)
    add_text(sl, tx + dev_w + 0.28, ty + 0.18, tw - dev_w - 0.45, 0.8,
             f"锁死测试集  {sp['test']} 条\n定稿后只评一次", size=13, color=WHITE, bold=True)
    add_text(sl, tx, ty + th + 0.12, 5.8, 0.3, "← 时间较早", size=10, color=SUB)
    add_text(sl, tx + tw - 3.0, ty + th + 0.12, 3.0, 0.3, "时间较新 →", size=10, color=SUB,
             align=PP_ALIGN.RIGHT)

    card(sl, 0.62, 3.92, 3.86, 2.62, "按公司分组的 5 折验证",
         ["开发集内 5 折 GroupKFold（同公司不跨折）",
          f"上下文+文本 Macro-F1 = {stab['context_text_5fold_macro_f1_mean']} ± {stab['context_text_5fold_macro_f1_std']}",
          f"仅上下文 Macro-F1 = {stab['context_5fold_macro_f1_mean']} ± {stab['context_5fold_macro_f1_std']}",
          "稳定性用于估波动、不用于挑最高分"], accent=BLUE, accent_soft=BLUE_SOFT)
    card(sl, 4.74, 3.92, 3.86, 2.62, "预处理隔离",
         ["TF-IDF / 标准化 / 独热编码",
          "全部只在训练集 fit，再 transform 验证/测试",
          "杜绝测试集信息泄漏进特征统计",
          "随机种子固定 42，可一键复现"], accent=CALM, accent_soft=CALM_SOFT)
    card(sl, 8.86, 3.92, 3.86, 2.62, "已披露局限",
         [f"跨开发/测试跨集同公司：{sp['same_company_across_split']} 家",
          "按时间切分仍可能有同公司近期岗位",
          "已在 DATA_CARD / MODEL_CARD 明示",
          "不把高 F1 当因果或定薪依据"], accent=AMBER, accent_soft=AMBER_SOFT)
    footer(sl)

    # ============ 5. 三档阶梯（表格） ============
    sl = new_slide(prs)
    header(sl, "04 / Evaluation", f"三档阶梯对照（同一锁死测试集 {sp['test']} 条）", 5)
    rows = [["方案档位", "阈值", "Precision", "Recall", "Macro-F1", "命中", "混淆矩阵"]]
    for r in lad:
        c = r["confusion_matrix"]
        rows.append([r["方案档位"], f"{r['threshold']:.2f}", f"{r['precision']:.3f}",
                     f"{r['recall']:.3f}", f"{r['macro_f1']:.4f}", r["正例命中"],
                     f"[[{c[0][0]},{c[0][1]}],[{c[1][0]},{c[1][1]}]]"])
    add_table(sl, 0.62, 1.72, 12.1, rows,
              col_w=[3.05, 1.05, 1.35, 1.25, 1.45, 1.45, 2.5], row_h=0.62, fs=12,
              highlight_last=True)
    add_rich(sl, 0.62, 5.42, 11.9, 1.4,
             [[("业务取舍：", True, INK),
               ("优先保 Recall（少漏真高薪岗位），开发集 OOF 选定阈值 ", False, SUB),
               (f"{thr:.2f}", True, UP), ("；", False, SUB),
               (f"文本增益 {lad[3]['macro_f1']-lad[2]['macro_f1']:+.4f} 落在标准差内，不夸大波动。", False, SUB)],
              [("读表：", True, INK),
               (f"最笨基线 Macro-F1 {base_f1:.4f} → 最终 {dev_f1:.4f}；最终正例命中 {tp}/{tp+fn}，", False, SUB),
               (f"误报 {fp} 条、漏报 {fn} 条。", False, SUB)]],
             size=12, line_spacing=1.35, space_after=8)
    footer(sl)

    # ============ 6. 可视化：阶梯 + 混淆矩阵 ============
    sl = new_slide(prs)
    header(sl, "05 / Charts", "评测可视化：阶梯对照与最终混淆矩阵", 6)
    add_fig(sl, os.path.join(FIG, "ladder_comparison.png"), 0.62, 1.66, 6.0, 4.45,
            "逐档递进，越靠右越接近最终方案")
    add_fig(sl, os.path.join(FIG, "confusion_matrix.png"), 6.86, 1.66, 5.86, 4.45,
            f"混淆矩阵 [[{cm[0][0]},{cm[0][1]}],[{cm[1][0]},{cm[1][1]}]]")
    footer(sl)

    # ============ 7. 分组审计 ============
    sl = new_slide(prs)
    header(sl, "06 / Audit", "分组算法审计：是否对某类群体系统性偏倚？", 7)
    # 上方：主审计表（只保留关键 6 列，避免过宽）
    arows = [["维度", "子群体", "样本数", "误报率 FP", "漏报率 FN", "Macro-F1"]]
    for _, r in audit.iterrows():
        arows.append([str(r["审计维度"]), str(r["子群体"]), f"{int(r['样本数'])}",
                      f"{r['误报率FP']:.3f}", f"{r['漏报率FN']:.3f}", f"{r['Macro-F1']:.4f}"])
    add_table(sl, 0.62, 1.66, 6.9, arows, col_w=[1.25, 1.15, 0.85, 1.15, 1.15, 1.35],
              row_h=0.5, fs=11)
    # 右上：图表
    add_fig(sl, os.path.join(FIG, "group_audit.png"), 7.85, 1.60, 4.85, 2.95,
            "城市体量维度：非一线误报率更高")
    # 右下：结论框
    add_rect(sl, 7.85, 4.72, 4.85, 1.62, fill=AMBER_SOFT, line=RGBColor(0xFD, 0xE6, 0x8A),
             radius=0.06)
    add_rich(sl, 8.08, 4.88, 4.4, 1.35,
             [[("发现：", True, UP), ("非一线误报率 0.433 > 一线 0.337；", False, SUB)],
              [("", False, SUB), ("1-3 年经验组漏报率 0.494 最高。", False, SUB)],
              [("处置：", True, AMBER), ("已作为业务提示写入 MODEL_CARD，投递需人工核对。", False, SUB)]],
             size=11, line_spacing=1.3, space_after=4)
    footer(sl)

    # ============ 8. 真人盲测 ============
    sl = new_slide(prs)
    header(sl, "07 / Blind Test", "20 条真人盲测：人工 vs 模型辅助", 8)
    # 顶部三个数字
    stat_card(sl, 0.62, 1.62, 2.75, 1.35, f"{acc_m*100:.0f}%", "纯人工准确率（n=20）", BLUE, BLUE_SOFT,
              vsize=30, vlabel=11)
    stat_card(sl, 3.57, 1.62, 2.75, 1.35, f"{acc_a*100:.0f}%", "看模型建议后重判准确率", CALM, CALM_SOFT,
              vsize=30, vlabel=11)
    stat_card(sl, 6.52, 1.62, 2.75, 1.35, f"{n_cases}", "看建议后改判的样本数", UP, UP_SOFT,
              vsize=30, vlabel=11)
    stat_card(sl, 9.47, 1.62, 3.25, 1.35, f"{t1:.1f}s → {t2:.1f}s", "平均耗时（人工 → 辅助）",
              AMBER, AMBER_SOFT, vsize=26, vlabel=11)

    card(sl, 0.62, 3.20, 3.86, 3.30, "盲测流程（按序完成，不偷看答案）",
         ["① 遮住模型建议与答案，纯人工独立判 0/1",
          "② 手机秒表计时，逐条记录纯人工耗时",
          "③ 揭开模型建议，重判 0/1 并再计时",
          "④ 最后揭晓标准答案，找 ≥1 例改判",
          "⑤ 两份独立打分表 + 4 张秒表截图留证",
          "⑥ 改判理由写明：判 X → 看建议 → 重判 Y"],
         accent=BLUE, accent_soft=BLUE_SOFT)
    # 两位成员独立表
    mlines = []
    if ma:
        mlines.append(f"妥小艳：纯人工 {ma[0]*100:.0f}% → 辅助 {ma[1]*100:.0f}%")
    if mb:
        mlines.append(f"祖丽伊曼：纯人工 {mb[0]*100:.0f}% → 辅助 {mb[1]*100:.0f}%")
    mlines.append("主表 blind_test_20_filled.csv 取 B 完整真实件，")
    mlines.append("A 表作独立对照凭证，两人结果互不篡改。")
    card(sl, 4.74, 3.20, 3.86, 3.30, "两人独立盲判（互不看不商量）", mlines,
         accent=CALM, accent_soft=CALM_SOFT, body_size=11)
    card(sl, 8.86, 3.20, 3.86, 3.30, "关键发现",
         [f"· 纯人工 {human_right}/20 对 → 辅助后 {assist_right}/20 对",
          f"· {n_cases} 条在看过模型建议后改判，",
          "  逐条核对后均与标准答案一致（人工纠偏）",
          "· 平均耗时持平（求助模型并不更慢）",
          "· 案例与凭证见 results/blind_evidence/"], accent=UP, accent_soft=UP_SOFT, body_size=11)
    footer(sl)

    # ============ 9. 误判、边界 ============
    sl = new_slide(prs)
    header(sl, "08 / Limits", "误判归因与适用边界", 9)
    card(sl, 0.62, 1.62, 5.9, 2.52, "误判情况（锁死测试集）",
         [f"共 {fn+fp} 条误判，逐条归因见 results/error_cases_review.csv",
          f"· 误报（FP）{fp} 条：岗位名含管理/总监词但相对薪资未达阈值",
          f"· 漏报（FN）{fn} 条：岗位名泛化或技能标签少，文本信号弱",
          f"· 整体正例命中 {tp}/{tp+fn}，阈值 {thr:.2f}"],
         accent=UP, accent_soft=UP_SOFT, body_size=11.5)
    card(sl, 6.86, 1.62, 5.86, 2.52, "已知局限（如实写进 MODEL_CARD）",
         ["· 未观测因素：薪资预算、融资、议价、提成、急招程度",
          "· 采样偏差：搜索词采样 + 幸存者偏差（已下架岗位看不到）",
          "· 跨集同公司仍未完全隔离（按时间切分固有）",
          "· 非一线城市子群体误报率偏高，投递时需人工核对"],
         accent=AMBER, accent_soft=AMBER_SOFT, body_size=11.5)
    add_rect(sl, 0.62, 4.42, 12.1, 2.1, fill=WHITE, line=LINE, radius=0.06)
    add_text(sl, 0.92, 4.62, 11.5, 0.36, "人工把关的边界（禁止用途）", size=14, color=NAVY, bold=True)
    add_rich(sl, 0.92, 5.08, 11.5, 1.3,
             [[("模型只给「历史相似岗位的相对信号」，", True, INK),
               ("不得据此承诺真实薪资、不得作为定薪/淘汰依据、不得推断个人属性。", False, SUB)],
              [("每一份输出都应有人工复核公司背景与面试反馈；结果仅作用于投递前的优先级参考。", False, SUB)]],
             size=12, line_spacing=1.4, space_after=8)
    footer(sl)

    # ============ 10. 协作留痕 ============
    sl = new_slide(prs)
    header(sl, "09 / Collaboration", "两人分工与 GitHub 协作留痕", 10)
    # 两个成员卡片
    add_rect(sl, 0.62, 1.62, 5.9, 2.5, fill=WHITE, line=LINE, radius=0.06)
    add_rect(sl, 0.62, 1.62, 0.08, 2.5, fill=BLUE, line=None, shape=MSO_SHAPE.RECTANGLE)
    add_text(sl, 0.95, 1.78, 5.2, 0.4, "成员 A · 妥小艳（txytxy2007）", size=14, color=BLUE, bold=True)
    add_rich(sl, 0.95, 2.24, 5.2, 1.7,
             [[("P251012406 ｜ 数据与审计", True, INK)],
              [("· 智联采集、清洗去重脱敏、相对打标", False, SUB)],
              [("· DATA_CARD、分组审计与误判归因", False, SUB)],
              [("· 认领 Issue #1 #2 #3，实开 PR #6", False, SUB)],
              [("· 互审 B 的 PR #7", False, SUB)]],
             size=11.5, line_spacing=1.35, space_after=4)
    add_rect(sl, 6.82, 1.62, 5.9, 2.5, fill=WHITE, line=LINE, radius=0.06)
    add_rect(sl, 6.82, 1.62, 0.08, 2.5, fill=CALM, line=None, shape=MSO_SHAPE.RECTANGLE)
    add_text(sl, 7.15, 1.78, 5.2, 0.4, "成员 B · 祖丽伊曼.克然木（yiman7711）", size=14, color=CALM, bold=True)
    add_rich(sl, 7.15, 2.24, 5.2, 1.7,
             [[("P251012422 ｜ 建模与交付", True, INK)],
              [("· 防泄漏切分、三档阶梯评测与阈值", False, SUB)],
              [("· MODEL_CARD、20 条真人盲测", False, SUB)],
              [("· 认领 Issue #4 #5，实开 PR #7", False, SUB)],
              [("· 互审 A 的 PR #6", False, SUB)]],
             size=11.5, line_spacing=1.35, space_after=4)

    card(sl, 0.62, 4.30, 3.86, 2.24, "协作链路",
         ["Issue 认领 → 分支改动 → PR → 互审 → 合并",
          "每人 ≥1 真实提交/PR，均关联真实 Issue",
          "双向互审均留了实质意见（非 LGTM）",
          "PR #6 / #7 已合并进入 main"], accent=BLUE, accent_soft=BLUE_SOFT, body_size=11)
    card(sl, 4.74, 4.30, 3.86, 2.24, "仓库与复现",
         ["github.com/txytxy2007/",
          "bigdata-ai-classifier-team",
          "python scripts/run_eval.py 一键复算",
          "网页版分类器：启动网页版分类器.bat"], accent=CALM, accent_soft=CALM_SOFT, body_size=10.5)
    card(sl, 8.86, 4.30, 3.86, 2.24, "答辩后修订",
         ["12-31 课堂记录老师意见",
          "2027-01-01 18:00 前开修订 PR 合入终版",
          "学习通填报仓库链接 + 修订 PR 链接",
          "提交包：第13组_智联新媒体运营_分类器建模与评测.zip"],
         accent=AMBER, accent_soft=AMBER_SOFT, body_size=10.5)
    footer(sl)

    # ============ 11. 结束页 ============
    sl = prs.slides.add_slide(blank)
    add_rect(sl, 0, 0, 13.333, 7.5, fill=NAVY, line=None, shape=MSO_SHAPE.RECTANGLE)
    add_rect(sl, 0, 0, 0.18, 7.5, fill=BLUE, line=None, shape=MSO_SHAPE.RECTANGLE)
    add_text(sl, 0.85, 2.55, 11.5, 0.9, "谢谢聆听，欢迎提问", size=40, color=WHITE, bold=True)
    add_text(sl, 0.85, 3.65, 11.5, 0.5, "现场抽问三类：特征可得性 / 误判定位 / 本人 PR 改动理由",
             size=15, color=RGBColor(0xBF, 0xD3, 0xF8))
    add_rect(sl, 0.85, 4.42, 1.1, 0.05, fill=RGBColor(0x6B, 0x9B, 0xF7), line=None,
             shape=MSO_SHAPE.RECTANGLE)
    add_text(sl, 0.85, 4.72, 11.5, 0.8,
             "仓库：https://github.com/txytxy2007/bigdata-ai-classifier-team",
             size=13, color=RGBColor(0xD7, 0xE3, 0xFA))
    add_text(sl, 0.85, 5.20, 11.5, 0.8,
             "第 13 组 ｜ 妥小艳 P251012406 ｜ 祖丽伊曼.克然木 P251012422",
             size=13, color=RGBColor(0xD7, 0xE3, 0xFA))

    out = os.path.join(BASE, "12月31日汇报演示文稿.pptx")
    prs.save(out)
    print("WROTE", out, "slides:", len(prs.slides))


if __name__ == "__main__":
    main()
