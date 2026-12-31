# -*- coding: utf-8 -*-
"""轻量可交互演示：输入岗位发布前字段，输出「相对高薪」概率与人工复核提示。

用法示例：
  python scripts/predict.py --title "新媒体运营经理" --education 本科 --exp "3-5年" \
      --city 北京 --industry "广告/公关/营销" --size "100-299人" --jd "负责团队管理与内容策略，统筹短视频投放与增长"

也被 scripts/web_app.py 复用：build_model() + predict_with_model() 保证网页版与命令行版
用的是同一个模型、同一套特征，结果完全一致。
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_eval as R  # noqa: E402

from scipy.sparse import csr_matrix, hstack  # noqa: E402


def build_model():
    """在时间切分后的开发集上训练最终模型（与 run_eval.py 完全一致），返回 (pipe, thr)。"""
    df = pd.read_csv(os.path.join(R.DATA_DIR, "analysis_table.csv"), encoding="utf-8-sig")
    df = df.sort_values("publish_time").reset_index(drop=True)
    dev = df.iloc[: int(len(df) * 0.75)].copy()
    pipe = R.make_features(dev, "context_text")
    Xtr = pipe.named_steps["pre"].fit_transform(dev)
    Xtr_t = pipe.named_steps["tfidf"].fit_transform(R.text_of(dev))
    pipe.named_steps["clf"].fit(hstack([csr_matrix(Xtr), Xtr_t]), dev["label"].values)
    with open(os.path.join(R.RES_DIR, "metrics_summary.json"), encoding="utf-8") as f:
        thr = float(json.load(f)["decision_threshold"])
    return pipe, thr


def featurize_one(params: dict) -> pd.DataFrame:
    """由岗位发布前字段构造单行特征 DataFrame（与训练管道严格对齐）。"""
    row = {
        "job_title": params.get("title", ""), "jd_text": params.get("jd", ""),
        "education": params.get("education", "本科"), "working_exp": params.get("exp", "1-3年"),
        "work_city": params.get("city", "北京"), "industry": params.get("industry", "互联网电商"),
        "company_size": params.get("size", "100-299人"), "company_property": params.get("property", "民营"),
        "skill_tags": params.get("skills", ""), "publish_month": 12,
    }
    one = pd.DataFrame([row])
    one["edu_ord"] = one["education"].map(R.EDU_ORDER).fillna(0).astype(int)
    one["exp_ord"] = one["working_exp"].map(R.EXP_ORDER).fillna(1).astype(int)
    one["size_ord"] = one["company_size"].map(R.SIZE_ORDER).fillna(2).astype(int)
    one["skill_count"] = one["skill_tags"].apply(lambda s: 0 if not s else len(str(s).split("|")))
    one["jd_len"] = one["jd_text"].str.len().astype(int)
    ts, js = one["job_title"].fillna(""), one["jd_text"].fillna("")
    one["rank_manager"] = ts.str.contains(r"经理|总监|主管|负责人|部长|组长|leader|head|总编|主编|vp", case=False, regex=True).astype(int)
    one["rank_senior"] = ts.str.contains(r"资深|高级|专家|senior|lead|首席|架构", case=False, regex=True).astype(int)
    one["rank_entry"] = ts.str.contains(r"助理|专员|初级|应届|实习|学徒", case=False, regex=True).astype(int)
    one["jd_mgmt_kw"] = js.str.count(r"团队管理|带团队|管理团队|统筹|搭建|体系|策略|预算|KPI|OKR|汇报|管理经验")
    one["jd_growth_kw"] = js.str.count(r"投放|ROI|转化|增长|GMV|数据分析|爆款|复盘|涨粉|变现|带货")
    one["city_tier"] = one["work_city"].apply(lambda c: "一线城市" if c in R.TIER1 else "非一线城市")
    return one


def predict_with_model(pipe, thr: float, params: dict) -> dict:
    """用已训练模型对单条岗位预测，返回结构化结果。"""
    one = featurize_one(params)
    Xone = pipe.named_steps["pre"].transform(one)
    Xone_t = pipe.named_steps["tfidf"].transform(R.text_of(one))
    prob = float(pipe.named_steps["clf"].predict_proba(hstack([csr_matrix(Xone), Xone_t]))[0, 1])
    verdict = "相对高薪档" if prob >= thr else "常规档"
    city_tier = one["city_tier"].iloc[0]
    return {
        "title": params.get("title", ""), "city": params.get("city", ""),
        "education": params.get("education", ""), "exp": params.get("exp", ""),
        "prob": prob, "thr": thr, "verdict": verdict, "city_tier": city_tier,
        "audit_note": "非一线城市子群体误报率偏高(0.4331)，建议优先人工核对薪资结构。"
                      if city_tier == "非一线城市" else "",
    }


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--title", required=True, help="岗位名称（发布前可得）")
    p.add_argument("--jd", default="", help="岗位职责/要求原文（发布前可得）")
    p.add_argument("--education", default="本科")
    p.add_argument("--exp", default="1-3年")
    p.add_argument("--city", default="北京")
    p.add_argument("--industry", default="互联网电商")
    p.add_argument("--size", default="100-299人")
    p.add_argument("--property", default="民营")
    p.add_argument("--skills", default="")
    a = p.parse_args()

    pipe, thr = build_model()
    r = predict_with_model(pipe, thr, vars(a))
    print(f"岗位：{r['title']} ｜ {r['city']} ｜ {r['education']} ｜ {r['exp']}")
    print(f"模型输出相对高薪概率：{r['prob']*100:.1f}%（决策阈值 {r['thr']*100:.0f}%）")
    print(f"建议标签：{r['verdict']}（仅作投递前初筛信号，须人工复核公司背景与面试反馈）")
    if r["audit_note"]:
        print(f"⚠️ 审计提示：{r['audit_note']}")


if __name__ == "__main__":
    main()
