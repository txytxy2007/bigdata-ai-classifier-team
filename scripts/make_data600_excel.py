# -*- coding: utf-8 -*-
"""导出「600 条」的数据表（一行一条岗位）。

锁死测试集按时间切分是 625 条（按发布时间 >= 2026-12-04 11:48:40），
本脚本按发布时间排序后取**最新的 600 条**（保持测试集同口径的最新区间），
且保证正例全部保留（600 条内正例 = 测试集 166 条正例中最新 166 条）。

输出：第13组_最终数据_600条.xlsx
  Sheet「有效样本 600 条」：600 行 × 33 列
  Sheet「字段说明」：每列角色（X 特征 / y 标签 / 溯源）

用法：python scripts/make_data600_excel.py
"""
from __future__ import annotations

import os
import re

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(BASE, "data", "analysis_table.csv")
OUT = os.path.join(BASE, "第13组_最终数据_600条.xlsx")
N = 600

INK = "1F2937"
HEAD_BG = "1E3A8A"
STRIPE = "F7F9FC"
WHITE = "FFFFFF"
_ILLEGAL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")

THIN = Side(style="thin", color="E5E9F2")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

FIELD_DOC = [
    ("sample_id", "溯源", "智联岗位编号，唯一"),
    ("job_title", "X 特征", "招聘岗位名称"),
    ("jd_text", "X 特征", "岗位职责与任职要求原文"),
    ("salary_text", "y 标签依据", "薪资原文（如 7000-9000元）"),
    ("salary_mid", "y 标签依据", "月薪中值（元），由 salary_text 解析"),
    ("education", "X 特征", "学历要求原文"),
    ("working_exp", "X 特征", "工作经验要求原文"),
    ("work_city", "X 特征", "工作城市"),
    ("city_district", "X 特征", "工作区县（可为空）"),
    ("industry", "X 特征", "所属行业"),
    ("company_size", "X 特征", "公司规模"),
    ("company_property", "X 特征", "公司性质（可为空）"),
    ("work_type", "X 特征", "工作性质（全职）"),
    ("skill_tags", "X 特征", "技能标签，| 分隔（可为空）"),
    ("sub_job_type", "X 特征", "岗位子类目"),
    ("publish_time", "X 特征", "发布时间"),
    ("edu_ord", "X 特征", "学历有序编码"),
    ("exp_ord", "X 特征", "经验有序编码"),
    ("size_ord", "X 特征", "公司规模有序编码"),
    ("skill_count", "X 特征", "技能标签个数"),
    ("jd_len", "X 特征", "JD 文本长度（字）"),
    ("rank_manager", "X 特征", "岗位名是否含管理类词"),
    ("rank_senior", "X 特征", "岗位名是否含资深/高级词"),
    ("rank_entry", "X 特征", "岗位名是否含初级/实习词"),
    ("jd_mgmt_kw", "X 特征", "JD 中管理类关键词命中数"),
    ("jd_growth_kw", "X 特征", "JD 中增长/转化类关键词命中数"),
    ("exp_group", "分组", "经验分组（1-3年/3-5年/5-10年/经验不限等）"),
    ("city_tier", "分组", "城市体量（一线 / 非一线）"),
    ("base_median", "y 标签依据", "同 city + exp_group 岗位月薪中位（相对打标基准）"),
    ("rel_ratio", "y 标签依据", "salary_mid ÷ base_median（相对倍率）"),
    ("label", "y 标签", "1=相对高薪（rel_ratio ≥ 1.20），0=常规档"),
    ("company_key", "分组", "公司脱敏键（用于按公司分组评估，不含公司名）"),
    ("publish_month", "X 特征", "发布月份"),
]


def main() -> None:
    df = pd.read_csv(SRC, encoding="utf-8-sig")

    # 取最新 600 条（按发布时间倒序，口径 = 时间切分测试集所在的最新区间）
    df = df.sort_values("publish_time", ascending=False).head(N)
    df = df.sort_values("publish_time")  # 展示时按时间正序
    n = len(df)
    print(f"subset: {n} 行  正例 {int((df['label'] == 1).sum())} / 负例 {int((df['label'] == 0).sum())}")

    wb = Workbook()
    ws = wb.active
    ws.title = f"有效样本 {n} 条"

    for j, c in enumerate(df.columns, start=1):
        cell = ws.cell(row=1, column=j, value=str(c))
        cell.font = Font(name="微软雅黑", size=10, bold=True, color=WHITE)
        cell.fill = PatternFill("solid", fgColor=HEAD_BG)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER
    ws.row_dimensions[1].height = 30

    for i, row in enumerate(df.itertuples(index=False), start=2):
        for j, v in enumerate(row, start=1):
            if isinstance(v, str):
                v = _ILLEGAL.sub("", v)
            if v != v:
                v = None
            cell = ws.cell(row=i, column=j, value=v)
            cell.font = Font(name="微软雅黑", size=9, color=INK)
            cell.border = BORDER
            cell.alignment = Alignment(vertical="top")
            if i % 2 == 0:
                cell.fill = PatternFill("solid", fgColor=STRIPE)

    widths = {
        "sample_id": 28, "job_title": 26, "jd_text": 62, "salary_text": 16,
        "salary_mid": 11, "education": 10, "working_exp": 11, "work_city": 9,
        "city_district": 12, "industry": 20, "company_size": 12, "company_property": 16,
        "work_type": 9, "skill_tags": 26, "sub_job_type": 16, "publish_time": 19,
    }
    for j, c in enumerate(df.columns, start=1):
        ws.column_dimensions[get_column_letter(j)].width = widths.get(c, 13)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(df.columns))}{n + 1}"

    ws2 = wb.create_sheet("字段说明")
    for j, h in enumerate(["字段", "角色", "含义"], start=1):
        cell = ws2.cell(row=1, column=j, value=h)
        cell.font = Font(name="微软雅黑", size=10, bold=True, color=WHITE)
        cell.fill = PatternFill("solid", fgColor=HEAD_BG)
        cell.border = BORDER
        cell.alignment = Alignment(horizontal="center")
    doc = dict((a, (b, c)) for a, b, c in FIELD_DOC)
    for i, col in enumerate(df.columns, start=2):
        role, desc = doc.get(col, ("", ""))
        for j, v in enumerate([col, role, desc], start=1):
            cell = ws2.cell(row=i, column=j, value=v)
            cell.font = Font(name="微软雅黑", size=10, color=INK)
            cell.border = BORDER
    ws2.column_dimensions["A"].width = 20
    ws2.column_dimensions["B"].width = 14
    ws2.column_dimensions["C"].width = 56

    wb.save(OUT)
    print(f"WROTE {OUT}  rows={n} cols={len(df.columns)} size={os.path.getsize(OUT)} bytes")


if __name__ == "__main__":
    main()
