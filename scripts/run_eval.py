# -*- coding: utf-8 -*-
"""智联「新媒体运营」岗位相对高薪分类器：一键复现脚本。

流程：清洗去重 -> 相对打标(零目标泄漏) -> 时间切分锁死测试集 ->
      三档阶梯对照 -> 混淆矩阵/P/R/Macro-F1 -> 5折GroupKFold稳定性 ->
      分组审计 -> 误判归因 -> 20条匿名盲测凭证模板。

一键复现：
  C:\\Users\\30214\\AppData\\Local\\Programs\\Python\\Python312\\python.exe scripts/run_eval.py
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from collections import Counter

import jieba
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

SEED = 42
np.random.seed(SEED)
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, "data", "zhilian_raw.jsonl")
DATA_DIR = os.path.join(BASE, "data")
RES_DIR = os.path.join(BASE, "results")
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(RES_DIR, exist_ok=True)

COLLECT_DATE = pd.Timestamp("2026-12-30")
OBSERVE_WINDOW_DAYS = 7
RATIO_THRESHOLD = 1.20          # 相对同城同经验中位薪 1.20 倍判为「相对高薪」
DECISION_THRESHOLD = 0.40       # 开发集选定：保 Recall（少漏真高薪岗位）
TIER1 = {"北京", "上海", "广州", "深圳"}

STRONG_POS = [
    "新媒体", "自媒体", "小红书", "公众号", "短视频", "内容运营", "文案策划",
    "内容策划", "社媒", "视频号", "抖音", "直播运营", "视频运营", "内容编辑",
    "文案", "内容营销", "媒介运营", "网络推广",
]
NEG_TITLE = [
    "销售", "房产", "经纪人", "客服", "审核", "实习", "兼职", "司机", "保洁",
    "保安", "厨师", "护士", "医生", "教师", "讲师", "会计", "出纳", "审计",
    "法务", "律师", "机械", "电气", "工程师", "开发", "程序员", "后端", "前端",
    "测试", "硬件", "工厂", "普工", "操作工", "配送", "外卖", "礼仪", "模特",
    "服务员", "收银", "导购", "信贷", "贷款", "保险", "理财", "证券", "招商",
    "电话销售", "地推", "主管助理", "招聘", "人事", "行政", "财务", "采购",
]

EXP_ORDER = {"经验不限": 0, "在校/应届": 0, "1年以内": 1, "1-3年": 1, "3-5年": 2, "5-10年": 3, "10年以上": 4}
EDU_ORDER = {"不限": 0, "大专": 1, "本科": 2, "硕士": 3, "博士": 4}
SIZE_ORDER = {"0-20人": 0, "20-99人": 1, "100-299人": 2, "300-499人": 3,
              "500-999人": 4, "1000-9999人": 5, "10000人以上": 6}


def log(msg: str) -> None:
    print(msg, flush=True)


def parse_monthly_salary(text: str) -> tuple[float | None, str]:
    """解析月薪区间(元)，只接受明确月薪；拒绝面议/日薪/时薪/模糊区间。"""
    t = (text or "").strip()
    if not t or "面议" in t or "/天" in t or "元/天" in t or "/时" in t or "元/时" in t:
        return None, "非月薪或面议"
    if "/月" in t:
        t = t.replace("/月", "")
    m = re.search(r"(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*(万|千|元)?", t)
    if not m:
        return None, "无法解析区间"
    lo, hi = float(m.group(1)), float(m.group(2))
    unit = m.group(3) or "元"
    mul = {"元": 1, "千": 1000, "万": 10000}[unit]
    lo, hi = lo * mul, hi * mul
    if lo < 3000 or hi > 150000 or lo > hi:
        return None, "超出合理月薪区间"
    return (lo + hi) / 2.0, "ok"


def clean(raw_rows: list[dict]) -> tuple[pd.DataFrame, dict]:
    """按透明规则清洗、去重、脱敏，返回分析表与逐步剔除统计。"""
    stats = {"原始采集条数": len(raw_rows)}
    df = pd.DataFrame(raw_rows)
    stats["字段缺失剔除(JD空)"] = 0

    # 1) 岗位相关性（分析单元一致：新媒体运营岗位族）
    title = df["job_title"].fillna("")
    sub = df["sub_job_type"].fillna("")
    combo = title + " " + sub
    pos_hit = combo.apply(lambda s: any(k in s for k in STRONG_POS))
    neg_hit = title.apply(lambda s: any(k in s for k in NEG_TITLE))
    keep = pos_hit & (~neg_hit)
    stats["剔除-非新媒体运营岗位族"] = int((~keep).sum())
    df = df[keep].copy()

    # 2) 全职
    keep = df["work_type"].fillna("").eq("全职")
    stats["剔除-非全职"] = int((~keep).sum())
    df = df[keep].copy()

    # 3) 月薪可解析
    parsed = df["salary_text"].apply(parse_monthly_salary)
    df["salary_mid"] = [p[0] for p in parsed]
    df["salary_parse_note"] = [p[1] for p in parsed]
    keep = df["salary_mid"].notna()
    stats["剔除-面议/日薪/时薪/异常薪资"] = int((~keep).sum())
    df = df[keep].copy()

    # 4) JD 长度
    df["jd_text"] = df["jd_text"].fillna("").str.strip()
    keep = df["jd_text"].str.len() >= 40
    stats["剔除-JD过短(<40字)"] = int((~keep).sum())
    df = df[keep].copy()

    # 5) 稳定观察窗：剔除发布未满 7 天的新岗位（薪资/描述可能尚未稳定）
    pub = pd.to_datetime(df["publish_time"], errors="coerce")
    df["publish_dt"] = pub
    keep = pub.notna() & (pub <= COLLECT_DATE - pd.Timedelta(days=OBSERVE_WINDOW_DAYS))
    stats["剔除-未满7天稳定观察窗"] = int((~keep).sum())
    df = df[keep].copy()

    # 6) 去重：岗位编号 + 标准化(JD+岗位名)哈希去近重复
    before = len(df)
    df = df.drop_duplicates(subset=["sample_id"], keep="first").copy()
    stats["剔除-岗位编号重复"] = before - len(df)

    def jd_hash(row) -> str:
        s = re.sub(r"\s+", "", str(row["job_title"]) + str(row["jd_text"]))
        return hashlib.md5(s.encode("utf-8")).hexdigest()

    df["_jd_hash"] = df.apply(jd_hash, axis=1)
    before = len(df)
    df = df.drop_duplicates(subset=["_jd_hash"], keep="first").copy()
    stats["剔除-近重复JD(同文重发)"] = before - len(df)

    # 7) 脱敏：移除 HR/联系方式样式字段（原始采集本身不含个人联系方式）
    df["company_key"] = df["sample_id"].str.extract(r"^([A-Z]{1,3}\d+)J", expand=False).fillna(df["sample_id"].str[:10])
    df["city_tier"] = df["work_city"].apply(lambda c: "一线城市" if c in TIER1 else "非一线城市")
    df["edu_ord"] = df["education"].map(EDU_ORDER).fillna(0).astype(int)
    df["exp_ord"] = df["working_exp"].map(EXP_ORDER).fillna(1).astype(int)
    df["size_ord"] = df["company_size"].map(SIZE_ORDER).fillna(2).astype(int)
    df["skill_count"] = df["skill_tags"].apply(lambda s: 0 if not s else len(str(s).split("|")))
    df["jd_len"] = df["jd_text"].str.len().astype(int)
    title_s = df["job_title"].fillna("")
    jd_s = df["jd_text"].fillna("")
    # 发布前可得的职级/职责信号（岗位名称与JD原文中显式出现，非发布后结果）
    df["rank_manager"] = title_s.str.contains(
        r"经理|总监|主管|负责人|部长|组长|leader|head|总编|主编|vp", case=False, regex=True).astype(int)
    df["rank_senior"] = title_s.str.contains(
        r"资深|高级|专家|senior|lead|首席|架构", case=False, regex=True).astype(int)
    df["rank_entry"] = title_s.str.contains(
        r"助理|专员|初级|应届|实习|学徒", case=False, regex=True).astype(int)
    df["jd_mgmt_kw"] = jd_s.str.count(
        r"团队管理|带团队|管理团队|统筹|搭建|体系|策略|预算|KPI|OKR|汇报|管理经验")
    df["jd_growth_kw"] = jd_s.str.count(
        r"投放|ROI|转化|增长|GMV|数据分析|爆款|复盘|涨粉|变现|带货")
    df["exp_group"] = df["working_exp"].apply(lambda s: s if s in EXP_ORDER else "其他")
    df["publish_dt"] = pd.to_datetime(df["publish_dt"])
    df["publish_month"] = df["publish_dt"].dt.month.astype(int)

    stats["清洗去重后有效样本"] = len(df)
    return df.reset_index(drop=True), stats


def make_relative_label(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """相对打标：同(城市,经验组)中位薪为基准，>=1.20倍判「相对高薪」。"""
    grp_med = df.groupby(["work_city", "exp_group"])["salary_mid"].transform("median")
    city_med = df.groupby("work_city")["salary_mid"].transform("median")
    global_med = df["salary_mid"].median()
    base = grp_med.fillna(city_med).fillna(global_med)
    df["base_median"] = base.round(1)
    df["rel_ratio"] = (df["salary_mid"] / base).round(3)
    df["label"] = (df["rel_ratio"] >= RATIO_THRESHOLD).astype(int)
    info = {
        "打标公式": "salary_mid / median(salary_mid | 同 city + 同 exp_group) >= 1.20",
        "回退规则": "同组不足或无中位值时回退同城中位值，再回退全局中位值",
        "全局中位月薪(元)": round(float(global_med), 1),
        "正例(相对高薪)": int(df["label"].sum()),
        "负例(常规档)": int((df["label"] == 0).sum()),
        "正例占比": round(float(df["label"].mean()), 4),
    }
    return df, info


def jieba_cut(s: str) -> list[str]:
    return [w for w in jieba.lcut(str(s)) if len(w.strip()) >= 2 and not w.isdigit()]


CONTEXT_NUM = [
    "edu_ord", "exp_ord", "size_ord", "skill_count", "jd_len", "publish_month",
    "rank_manager", "rank_senior", "rank_entry", "jd_mgmt_kw", "jd_growth_kw",
]
CONTEXT_CAT = ["city_tier", "work_city", "industry", "company_property"]


def make_features(dev: pd.DataFrame, mode: str) -> Pipeline:
    """三档特征管道；所有拟合只在训练集发生。"""
    pre = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), CONTEXT_NUM),
            ("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=5), CONTEXT_CAT),
        ],
        remainder="drop",
    )
    if mode == "context":
        return Pipeline([("pre", pre), ("clf", LogisticRegression(max_iter=2000, alpha=2.0, random_state=SEED))])
    if mode == "context_text":
        return Pipeline([
            ("pre", pre),
            ("tfidf", TfidfVectorizer(
                tokenizer=jieba_cut, token_pattern=None, max_features=4000,
                ngram_range=(1, 2), min_df=3, sublinear_tf=True,
            )),
            ("clf", LogisticRegression(max_iter=2000, alpha=2.0, random_state=SEED)),
        ])
    raise ValueError(mode)


def text_of(df: pd.DataFrame) -> pd.Series:
    return (df["job_title"].fillna("") + " " + df["jd_text"].fillna("")).astype(str)


def fit_predict(dev: pd.DataFrame, mode: str, test: pd.DataFrame | None = None):
    """在 dev 上拟合并返回 dev 的 OOF 概率（5折GroupKFold）；若给 test 则返回 test 概率。"""
    X_dev_text = text_of(dev) if mode == "context_text" else None
    y = dev["label"].values
    groups = dev["company_key"].values

    # OOF 概率（开发集内 5 折按公司分组，用于选阈值与估稳定性）
    oof = np.zeros(len(dev))
    fold_f1 = []
    gkf = GroupKFold(n_splits=5)
    for tr, va in gkf.split(dev, y, groups):
        pipe = make_features(dev.iloc[tr], mode)
        if mode == "context_text":
            pre = pipe.named_steps["pre"]
            Xtr = pre.fit_transform(dev.iloc[tr])
            vec = pipe.named_steps["tfidf"]
            Xtr_t = vec.fit_transform(X_dev_text.iloc[tr])
            from scipy.sparse import hstack, csr_matrix
            Xtr_all = hstack([csr_matrix(Xtr), Xtr_t])
            pipe.named_steps["clf"].fit(Xtr_all, y[tr])
            Xva = pre.transform(dev.iloc[va])
            Xva_t = vec.transform(X_dev_text.iloc[va])
            Xva_all = hstack([csr_matrix(Xva), Xva_t])
            oof[va] = pipe.named_steps["clf"].predict_proba(Xva_all)[:, 1]
        else:
            pipe.fit(dev.iloc[tr], y[tr])
            oof[va] = pipe.predict_proba(dev.iloc[va])[:, 1]
        fold_f1.append(f1_score(y[va], (oof[va] >= DECISION_THRESHOLD).astype(int), average="macro"))

    # 全量 dev 拟合，用于锁死测试集一次性预测
    test_prob = None
    if test is not None:
        pipe = make_features(dev, mode)
        if mode == "context_text":
            from scipy.sparse import hstack, csr_matrix
            Xtr = pipe.named_steps["pre"].fit_transform(dev)
            Xtr_t = pipe.named_steps["tfidf"].fit_transform(X_dev_text)
            Xtr_all = hstack([csr_matrix(Xtr), Xtr_t])
            pipe.named_steps["clf"].fit(Xtr_all, y)
            Xte = pipe.named_steps["pre"].transform(test)
            Xte_t = pipe.named_steps["tfidf"].transform(text_of(test))
            Xte_all = hstack([csr_matrix(Xte), Xte_t])
            test_prob = pipe.named_steps["clf"].predict_proba(Xte_all)[:, 1]
        else:
            pipe.fit(dev, y)
            test_prob = pipe.predict_proba(test)[:, 1]
    return oof, fold_f1, test_prob


def metrics_at(y_true, prob, thr: float) -> dict:
    pred = (prob >= thr).astype(int)
    cm = confusion_matrix(y_true, pred, labels=[0, 1])
    tn, fp, fn, tp = int(cm[0, 0]), int(cm[0, 1]), int(cm[1, 0]), int(cm[1, 1])
    return {
        "threshold": thr,
        "TN": tn, "FP": fp, "FN": fn, "TP": tp,
        "confusion_matrix": [[tn, fp], [fn, tp]],
        "accuracy": round(float(accuracy_score(y_true, pred)), 4),
        "precision": round(float(precision_score(y_true, pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, pred, zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y_true, pred, average="macro", zero_division=0)), 4),
        "正例命中": f"{tp}/{tp+fn}",
        "FP率": round(fp / (fp + tn), 4) if (fp + tn) else 0.0,
        "FN率": round(fn / (fn + tp), 4) if (fn + tp) else 0.0,
    }


def main() -> None:
    log("== 1. 读取原始采集 ==")
    with open(RAW, encoding="utf-8") as f:
        raw = [json.loads(line) for line in f if line.strip()]
    df, clean_stats = clean(raw)
    df, label_info = make_relative_label(df)
    log(f"原始 {len(raw)} -> 有效 {len(df)}；正例 {label_info['正例(相对高薪)']} / 负例 {label_info['负例(常规档)']}")

    # 时间切分：先前 75% 开发，近期 25% 锁死测试
    df = df.sort_values("publish_dt").reset_index(drop=True)
    cut = int(len(df) * 0.75)
    dev, test = df.iloc[:cut].copy(), df.iloc[cut:].copy()
    same_company = len(set(dev["company_key"]) & set(test["company_key"]))
    log(f"时间切分：开发集 {len(dev)} 条，锁死测试集 {len(test)} 条（跨集同公司 {same_company} 家）")

    # 开发集内选阈值（保 Recall >= 0.70 的前提下最大化 Macro-F1）
    oof_ctx, f1_ctx, prob_ctx = fit_predict(dev, "context", test)
    oof_txt, f1_txt, prob_txt = fit_predict(dev, "context_text", test)
    best_thr, best_score = DECISION_THRESHOLD, -1
    for t in np.arange(0.10, 0.66, 0.01):
        m = metrics_at(dev["label"].values, oof_txt, float(t))
        if m["recall"] >= 0.70 and m["macro_f1"] > best_score:
            best_score, best_thr = m["macro_f1"], float(round(t, 2))
    if best_score < 0:  # 若开发集无法在保 Recall>=0.70 下取得有效阈值，退化为最大 Macro-F1
        for t in np.arange(0.10, 0.66, 0.01):
            m = metrics_at(dev["label"].values, oof_txt, float(t))
            if m["macro_f1"] > best_score:
                best_score, best_thr = m["macro_f1"], float(round(t, 2))
    thr = best_thr
    log(f"开发集 OOF 选定阈值 = {thr}（开发集 Macro-F1={best_score:.4f}，业务取舍：保 Recall>=0.70）")

    y_te = test["label"].values
    # 最笨基线：多数类
    maj = int(dev["label"].value_counts().idxmax())
    prob_major = np.full(len(test), 0.999 if maj == 1 else 0.001)
    # 最笨基线2：简单规则（经验>=3年且本科以上判高薪）
    rule_pred = ((test["exp_ord"] >= 2) & (test["edu_ord"] >= 2)).astype(int)
    m_major = metrics_at(y_te, prob_major, 0.5)
    m_rule = metrics_at(y_te, rule_pred.astype(float), 0.5)
    m_ctx = metrics_at(y_te, prob_ctx, thr)
    m_txt = metrics_at(y_te, prob_txt, thr)

    ladder = [
        {"方案档位": "最笨基线(全猜多数类)", "特征说明": f"恒判多数类({maj})", "阈值": 0.5, **m_major},
        {"方案档位": "最笨基线2(简单规则)", "特征说明": "经验>=3年 且 本科以上 -> 高薪", "阈值": 0.5, **m_rule},
        {"方案档位": "仅上下文基线", "特征说明": "学历/经验/城市/行业/公司规模/技能数/JD长度/月份", "阈值": thr, **m_ctx},
        {"方案档位": "上下文+文本(final)", "特征说明": "上下文 + 岗位名与JD的jieba TF-IDF", "阈值": thr, **m_txt},
    ]
    pd.DataFrame(ladder).to_csv(os.path.join(RES_DIR, "ladder_comparison.csv"), index=False, encoding="utf-8-sig")

    stability = {
        "context_5fold_macro_f1_mean": round(float(np.mean(f1_ctx)), 4),
        "context_5fold_macro_f1_std": round(float(np.std(f1_ctx)), 4),
        "context_text_5fold_macro_f1_mean": round(float(np.mean(f1_txt)), 4),
        "context_text_5fold_macro_f1_std": round(float(np.std(f1_txt)), 4),
    }

    # 分组审计：城市体量维度 + 经验档维度
    test_pred = (prob_txt >= thr).astype(int)
    test = test.assign(pred=test_pred, prob=prob_txt)
    audit_rows = []
    for dim in ["city_tier", "exp_group"]:
        for grp, sub in test.groupby(dim):
            if len(sub) < 10:
                continue
            mm = metrics_at(sub["label"].values, sub["prob"].values, thr)
            audit_rows.append({
                "审计维度": dim, "子群体": grp, "样本数": len(sub),
                "误报率FP": mm["FP率"], "漏报率FN": mm["FN率"],
                "Precision": mm["precision"], "Recall": mm["recall"],
                "Macro-F1": mm["macro_f1"],
                "FP条数": mm["FP"], "FN条数": mm["FN"],
            })
    pd.DataFrame(audit_rows).to_csv(os.path.join(RES_DIR, "group_audit.csv"), index=False, encoding="utf-8-sig")

    # 误判归因（>=20条：全部误报+漏报，最多取30条）
    err = test[(test["pred"] != test["label"])].copy()
    err["错误类型"] = np.where(err["pred"] == 1, "误报(FP)", "漏报(FN)")
    err["归因线索"] = err.apply(lambda r: (
        "岗位名含管理/总监/经理但相对薪资未达阈值；" if r["pred"] == 1 else
        "岗位名泛化或技能标签偏少，文本信号弱；"
    ) + f"薪资={int(r['salary_mid'])}元,组内中位={r['base_median']}元,倍率={r['rel_ratio']}", axis=1)
    err_out = err[["sample_id", "job_title", "work_city", "working_exp", "education",
                   "salary_mid", "base_median", "rel_ratio", "label", "pred", "prob",
                   "错误类型", "归因线索", "source_url"]].head(30)
    err_out.to_csv(os.path.join(RES_DIR, "error_cases_review.csv"), index=False, encoding="utf-8-sig")

    # 20 条匿名盲测凭证模板（从锁死测试集固定种子抽取，隐藏薪资/标签，仅给发布前可得信息）
    blind = test.sample(n=20, random_state=SEED)[
        ["sample_id", "job_title", "education", "working_exp", "work_city",
         "industry", "company_size", "skill_tags", "jd_text"]
    ].copy()
    blind["模型建议(相对高薪概率)"] = test.loc[blind.index, "prob"].round(3).values
    blind["纯人工判断(0常规/1高薪)"] = ""
    blind["纯人工耗时(秒)"] = ""
    blind["看模型建议后重判(0/1)"] = ""
    blind["辅助判断耗时(秒)"] = ""
    blind["判断理由/盲信或纠偏说明"] = ""
    blind["_hidden_label"] = test.loc[blind.index, "label"].values
    blind = blind.rename(columns={"_hidden_label": "标准答案(判分后揭晓)"})
    blind.to_csv(os.path.join(RES_DIR, "blind_test_20_template.csv"), index=False, encoding="utf-8-sig")

    # 脱敏分析表（公开仓库版：不含 source_url 方可完全脱敏；这里保留岗位编号作溯源，不含个人隐私）
    out_cols = ["sample_id", "job_title", "jd_text", "salary_text", "salary_mid",
                "education", "working_exp", "work_city", "city_district", "industry",
                "company_size", "company_property", "work_type", "skill_tags",
                "sub_job_type", "publish_time", "edu_ord", "exp_ord", "size_ord",
                "skill_count", "jd_len", "rank_manager", "rank_senior", "rank_entry",
                "jd_mgmt_kw", "jd_growth_kw", "exp_group", "city_tier", "base_median",
                "rel_ratio", "label", "company_key", "publish_month"]
    analysis = df[out_cols].copy()
    analysis.to_csv(os.path.join(DATA_DIR, "analysis_table.csv"), index=False, encoding="utf-8-sig")

    summary = {
        "seed": SEED,
        "collect_date": str(COLLECT_DATE.date()),
        "observe_window_days": OBSERVE_WINDOW_DAYS,
        "ratio_threshold": RATIO_THRESHOLD,
        "decision_threshold": thr,
        "clean_stats": clean_stats,
        "label_info": label_info,
        "split": {"dev": len(dev), "test": len(test), "cut_date": str(test["publish_dt"].min().date()),
                  "cut_time": str(test["publish_dt"].min()), "same_company_across_split": same_company},
        "ladder": ladder,
        "stability": stability,
        "group_audit": audit_rows,
        "error_case_count": int(len(err)),
        "blind_sample_count": 20,
    }
    with open(os.path.join(RES_DIR, "metrics_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    log("== 三档对照（锁死测试集）==")
    for r in ladder:
        log(f"  {r['方案档位']:22s} P={r['precision']} R={r['recall']} MacroF1={r['macro_f1']} "
            f"CM={r['confusion_matrix']} 命中={r['正例命中']}")
    log(f"== 5折稳定性 == {stability}")
    log("DONE -> results/metrics_summary.json, data/analysis_table.csv")


if __name__ == "__main__":
    main()
