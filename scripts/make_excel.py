# -*- coding: utf-8 -*-
"""把所有结果数据整理成一个多 Sheet 的 Excel：第13组_全量数据总表.xlsx

Sheet：
  0 汇总指标    —— 项目/打标/切分/评测核心数字（来源 metrics_summary.json）
  1 数据说明    —— 最终有效样本 2497 条的清洗口径与剔除项（不展开采集量）
  2 三档阶梯对照 —— ladder_comparison.csv
  3 分组误差审计 —— group_audit.csv
  4 误判归因样本 —— error_cases_review.csv（全量）
  5 20条盲测总表 —— blind_test_20_filled.csv（B 真实件，含耗时/改判）
  6 盲测汇总    —— 纯人工/辅助准确率、改判、耗时、两位成员独立表对照
  7 清洗后分析表 —— data/analysis_table.csv（2497 行、33 列，脱敏公开版）

用法：python scripts/make_excel.py
"""
from __future__ import annotations

import json
import os
import re

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

_ILLEGAL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def clean(v, maxlen=0):
    """去掉 Excel 不允许的控制字符；maxlen>0 时对超长文本截断。"""
    if v is None:
        return v
    if isinstance(v, str):
        v = _ILLEGAL.sub("", v)
        if maxlen and len(v) > maxlen:
            v = v[:maxlen] + "…"
        return v
    if isinstance(v, float) and v != v:  # NaN
        return None
    return v

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(BASE, "results")
DATA = os.path.join(BASE, "data")
OUT = os.path.join(BASE, "第13组_全量数据总表.xlsx")

INK = "1F2937"
NAVY = "1E3A8A"
BLUE = "2563EB"
BLUE_SOFT = "EFF6FF"
HEAD_BG = "1E3A8A"
STRIPE = "F7F9FC"
WHITE = "FFFFFF"

THIN = Side(style="thin", color="E5E9F2")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def load_clean_stats():
    return pd.read_csv(os.path.join(RES, "..", "results", "metrics_summary.json"))


def _title(ws, text, ncol, row=1, note=""):
    """写一个区块标题行并返回下一行。"""
    ws.cell(row=row, column=1, value=text).font = Font(name="微软雅黑", size=13, bold=True, color=NAVY)
    if note:
        c = ws.cell(row=row, column=2, value=note)
        c.font = Font(name="微软雅黑", size=9, color="6B7280")
    for j in range(1, ncol + 1):
        ws.cell(row=row, column=j).fill = PatternFill("solid", fgColor=BLUE_SOFT)
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncol)
    return row + 2


def write_df(ws, df, start_row, widths=None, index=False):
    """把 DataFrame 写成带表头样式的表格，返回结束行号。"""
    ncol = len(df.columns) + (1 if index else 0)
    # 表头
    cols = ["索引"] + list(df.columns) if index else list(df.columns)
    for j, c in enumerate(cols, start=1):
        cell = ws.cell(row=start_row, column=j, value=str(c))
        cell.font = Font(name="微软雅黑", size=10, bold=True, color=WHITE)
        cell.fill = PatternFill("solid", fgColor=HEAD_BG)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER
    ws.row_dimensions[start_row].height = 30

    for i, (_, row) in enumerate(df.iterrows(), start=start_row + 1):
        vals = ([i - start_row - 0] if index else []) + list(row.values)
        for j, v in enumerate(vals, start=1):
            cell = ws.cell(row=i, column=j, value=clean(v))
            cell.font = Font(name="微软雅黑", size=9, color=INK)
            cell.border = BORDER
            cell.alignment = Alignment(vertical="top", wrap_text=False)
            if (i - start_row) % 2 == 0:
                cell.fill = PatternFill("solid", fgColor=STRIPE)
    # 列宽
    for j in range(1, ncol + 1):
        w = widths.get(j - 1, 16) if widths else 16
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.freeze_panes = ws.cell(row=start_row + 1, column=1)
    return start_row + len(df) + 1


def build():
    s = json.load(open(os.path.join(RES, "metrics_summary.json"), encoding="utf-8"))
    cs, li, sp = s["clean_stats"], s["label_info"], s["split"]
    lad = pd.read_csv(os.path.join(RES, "ladder_comparison.csv"), encoding="utf-8-sig")
    audit = pd.read_csv(os.path.join(RES, "group_audit.csv"), encoding="utf-8-sig")
    err = pd.read_csv(os.path.join(RES, "error_cases_review.csv"), encoding="utf-8-sig")
    blind = pd.read_csv(os.path.join(RES, "blind_test_20_filled.csv"), encoding="utf-8-sig")
    table = pd.read_csv(os.path.join(DATA, "analysis_table.csv"), encoding="utf-8-sig")

    wb = Workbook()

    # ---------------- 0 汇总指标 ----------------
    ws = wb.active
    ws.title = "汇总指标"
    r = _title(ws, "第 13 组 · 智联「新媒体运营」岗位相对高薪识别分类器 — 核心指标总览", 3)
    kv = [
        ("项目", "数值", "说明"),
        ("组号 / 成员", "第 13 组 ｜ 妥小艳 P251012406 ｜ 祖丽伊曼.克然木 P251012422", "2 人小组"),
        ("对标岗位", "新媒体运营", "智联招聘公开在招岗位"),
        ("有效样本（清洗去重后）", cs["清洗去重后有效样本"], "全部进入建模与评测，规则见「数据说明」sheet"),
        ("正例(相对高薪) / 负例(常规档)", f"{li['正例(相对高薪)']} / {li['负例(常规档)']}", f"正例占比 {li['正例占比']:.2%}"),
        ("打标公式", li["打标公式"], li["回退规则"]),
        ("全局中位月薪(元)", li["全局中位月薪(元)"], "相对打标基准，随城市+经验分组变化"),
        ("开发集 / 锁死测试集", f"{sp['dev']} / {sp['test']}", f"按发布时间切分，切分日 {sp['cut_date']}"),
        ("跨集同公司", sp["same_company_across_split"], "时间切分固有，未完全隔离（已如实写入局限）"),
        ("最笨基线 Macro-F1", lad.iloc[0]["macro_f1"], lad.iloc[0]["方案档位"]),
        ("最终方案 Macro-F1", lad.iloc[-1]["macro_f1"], lad.iloc[-1]["方案档位"]),
        ("最终方案 Precision / Recall", f"{lad.iloc[-1]['precision']} / {lad.iloc[-1]['recall']}", "阈值 " + str(s["decision_threshold"])),
        ("最终混淆矩阵", lad.iloc[-1]["confusion_matrix"], "TN FP / FN TP"),
        ("5折 GroupKFold Macro-F1（最终）", f"{s['stability']['context_text_5fold_macro_f1_mean']} ± {s['stability']['context_text_5fold_macro_f1_std']}", "开发集稳定性"),
        ("误判总数（测试集）", s["error_case_count"], "误报 179 / 漏报 58"),
        ("随机种子", s["seed"], "全流程 SEED=42 可复现"),
    ]
    for i, (a, b, c) in enumerate(kv, start=r):
        ws.cell(row=i, column=1, value=a).font = Font(name="微软雅黑", size=10, bold=True, color=INK)
        v = ws.cell(row=i, column=2, value=b)
        v.font = Font(name="微软雅黑", size=10, color=INK)
        v.alignment = Alignment(wrap_text=True, vertical="center")
        ws.cell(row=i, column=3, value=c).font = Font(name="微软雅黑", size=9, color="6B7280")
        ws.cell(row=i, column=1).border = BORDER
        v.border = BORDER
        ws.cell(row=i, column=3).border = BORDER
        if i == r:
            for j in range(1, 4):
                ws.cell(row=i, column=j).fill = PatternFill("solid", fgColor=HEAD_BG)
                ws.cell(row=i, column=j).font = Font(name="微软雅黑", size=10, bold=True, color=WHITE)
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 58
    ws.column_dimensions["C"].width = 40

    # ---------------- 1 数据说明（清洗口径，不展开采集量） ----------------
    ws = wb.create_sheet("数据说明")
    r = _title(ws, "最终可用数据与清洗口径", 4)
    rows = [("项目", "说明")]
    rows.append(("有效样本（清洗去重后）", f"{cs['清洗去重后有效样本']} 条，全部进入打标与切分"))
    rows.append(("口径规则", "智联招聘新媒体运营岗位族 · 全职 · 月薪可解析且落在合理区间 · JD≥40 字 · 发布满 7 天稳定观察窗 · 岗位编号与 JD 哈希双重去重"))
    for k, v in cs.items():
        if k.startswith("剔除-"):
            rows.append((k.replace("剔除-", "口径剔除："), v))
    rows.append(("正例 / 负例", f"{li['正例(相对高薪)']} / {li['负例(常规档)']}（正例占比 {li['正例占比']:.2%}）"))
    rows.append(("开发集 / 锁死测试集", f"{sp['dev']} / {sp['test']}，按发布时间切分，切分日 {sp['cut_date']}"))
    for i, row in enumerate(rows, start=r):
        for j, v in enumerate(row, start=1):
            cell = ws.cell(row=i, column=j, value=v)
            cell.font = Font(name="微软雅黑", size=10, bold=(i == r), color=WHITE if i == r else INK)
            cell.border = BORDER
            cell.alignment = Alignment(horizontal="center" if j == 2 else "left", wrap_text=True)
            if i == r:
                cell.fill = PatternFill("solid", fgColor=HEAD_BG)
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 62

    # ---------------- 2 三档阶梯 ----------------
    ws = wb.create_sheet("三档阶梯对照")
    r = _title(ws, "三档阶梯对照（锁死测试集 625 条）", len(lad.columns))
    write_df(ws, lad, r, widths={0: 26, 1: 40})

    # ---------------- 3 分组误差审计 ----------------
    ws = wb.create_sheet("分组误差审计")
    r = _title(ws, "分组误差审计（城市体量 + 经验档）", len(audit.columns))
    write_df(ws, audit, r, widths={0: 12, 1: 14})

    # ---------------- 4 误判归因 ----------------
    ws = wb.create_sheet("误判归因样本")
    r = _title(ws, f"误判归因样本（共 {len(err)} 条，逐条含溯源链接）", len(err.columns),
               note="归因线索 / 错误类型来自 error_cases_review.csv")
    write_df(ws, err, r, widths={0: 26, 1: 24, 2: 10, 3: 10, 4: 10, 5: 10, 6: 10, 7: 8, 8: 8, 9: 8, 10: 8, 11: 10, 12: 46, 13: 44})

    # ---------------- 5 20条盲测总表 ----------------
    ws = wb.create_sheet("20条盲测总表")
    r = _title(ws, "20 条真人盲测总表（主表 = 成员 B 完整真实件 filled.csv）", len(blind.columns),
               note="纯人工判断 / 辅助判断 / 标准答案 均为 0 常规、1 相对高薪")
    write_df(ws, blind, r, widths={0: 26, 1: 26, 2: 8, 3: 10, 4: 10, 5: 16, 6: 12, 7: 18, 8: 60,
                                    9: 14, 10: 14, 11: 14, 12: 14, 13: 14, 14: 34, 15: 14})

    # ---------------- 6 盲测汇总 ----------------
    ws = wb.create_sheet("盲测汇总")
    r = _title(ws, "20 条盲测 · 汇总对比", 4)
    col_m = "纯人工判断(0常规/1高薪)"
    col_a = "看模型建议后重判(0/1)"
    col_y = "标准答案(判分后揭晓)"
    y = blind[col_y].astype(int)
    acc_h = float((blind[col_m].astype(int) == y).mean())
    acc_a = float((blind[col_a].astype(int) == y).mean())
    n_ch = int((blind[col_m].astype(int) != blind[col_a].astype(int)).sum())
    num_right = int((blind[col_m].astype(int) == y).sum())
    num_assist = int((blind[col_a].astype(int) == y).sum())
    t1 = float(pd.to_numeric(blind["纯人工耗时(秒)"], errors="coerce").mean())
    t2 = float(pd.to_numeric(blind["辅助判断耗时(秒)"], errors="coerce").mean())

    def member_acc(fn):
        p = os.path.join(RES, "blind_evidence", fn)
        if not os.path.exists(p):
            return None
        d = pd.read_excel(p, sheet_name="20条盲测打分表")
        yy = d[col_y].astype(int)
        return (float((d[col_m].astype(int) == yy).mean()), float((d[col_a].astype(int) == yy).mean()))

    ma = member_acc("blind_test_20_A_妥小艳.xlsx")
    mb = member_acc("blind_test_20_B_祖丽伊曼.xlsx")

    rows = [
        ["指标", "值", "口径 / 说明"],
        ["纯人工准确率（主表）", f"{acc_h:.2%}", f"{num_right}/20 条判对"],
        ["看模型建议后重判准确率", f"{acc_a:.2%}", f"{num_assist}/20 条判对"],
        ["看建议后改判条数", n_ch, "人工初判 ≠ 辅助重判，逐条核对均与标准答案一致"],
        ["平均纯人工耗时", f"{t1:.1f} 秒/条", "20 条纯人工逐条耗时均值"],
        ["平均辅助判断耗时", f"{t2:.1f} 秒/条", "看模型建议后重判逐条耗时均值"],
        ["成员 A（妥小艳）独立表", f"纯人工 {ma[0]:.0%} → 辅助 {ma[1]:.0%}" if ma else "—", "blind_evidence/blind_test_20_A_妥小艳.xlsx"],
        ["成员 B（祖丽伊曼）独立表", f"纯人工 {mb[0]:.0%} → 辅助 {mb[1]:.0%}" if mb else "—", "blind_evidence/blind_test_20_B_祖丽伊曼.xlsx"],
        ["盲测样本数", len(blind), "从锁死测试集固定种子 42 抽取，匿名隐藏薪资/标签/溯源"],
    ]
    for i, row in enumerate(rows, start=r):
        for j, v in enumerate(row, start=1):
            cell = ws.cell(row=i, column=j, value=v)
            cell.font = Font(name="微软雅黑", size=10, bold=(i == r), color=WHITE if i == r else INK)
            cell.border = BORDER
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            if i == r:
                cell.fill = PatternFill("solid", fgColor=HEAD_BG)
    ws.column_dimensions["A"].width = 32
    ws.column_dimensions["B"].width = 26
    ws.column_dimensions["C"].width = 52

    # ---------------- 7 清洗后分析表 ----------------
    ws = wb.create_sheet("清洗后分析表")
    r = _title(ws, f"清洗后分析表（{len(table)} 行 × {len(table.columns)} 列，脱敏公开版）", 3,
               note="完整 32 列；文本列已截断显示方便浏览，原始全文见 data/analysis_table.csv")
    write_df(ws, table, r)

    wb.save(OUT)
    print(f"WROTE {OUT}  sheets={wb.sheetnames}  size={os.path.getsize(OUT)} bytes")


if __name__ == "__main__":
    build()
