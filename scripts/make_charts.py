# -*- coding: utf-8 -*-
"""生成 3 张评测可视化图，供报告 PDF 与汇报 PPT 引用。"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(BASE, "results")
FIG = os.path.join(RES, "figures")
os.makedirs(FIG, exist_ok=True)

FONT = r"C:\Windows\Fonts\simhei.ttf"
font_manager.fontManager.addfont(FONT)
plt.rcParams["font.sans-serif"] = ["SimHei"]
plt.rcParams["axes.unicode_minus"] = False
NAVY = "#1F4E79"
BLUE = "#4A90D9"
ORANGE = "#E67E22"
RED = "#C0392B"
GREEN = "#27AE60"


def load():
    with open(os.path.join(RES, "metrics_summary.json"), encoding="utf-8") as f:
        return json.load(f)


def chart_ladder(s):
    lad = s["ladder"]
    labels = ["多数类\n基线", "简单规则\n基线", "仅上下文", "上下文+文本\n(最终)"]
    f1 = [r["macro_f1"] for r in lad]
    prec = [r["precision"] for r in lad]
    rec = [r["recall"] for r in lad]
    x = np.arange(len(labels))
    w = 0.26
    fig, ax = plt.subplots(figsize=(8.2, 3.9), dpi=160)
    ax.bar(x - w, prec, w, label="Precision", color=BLUE)
    ax.bar(x, rec, w, label="Recall", color=ORANGE)
    ax.bar(x + w, f1, w, label="Macro-F1", color=NAVY)
    for i in range(len(labels)):
        ax.text(x[i] + w, f1[i] + 0.012, f"{f1[i]:.3f}", ha="center", va="bottom", fontsize=8, color=NAVY)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9)
    ax.set_ylim(0, 0.85)
    ax.set_ylabel("指标值", fontsize=10)
    ax.set_title("三档阶梯对照（同一锁死测试集 625 条，阈值 0.26）", fontsize=11, color=NAVY, pad=10)
    ax.legend(fontsize=9, loc="upper left")
    ax.grid(axis="y", alpha=0.25, linestyle="--")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    p = os.path.join(FIG, "ladder_comparison.png")
    fig.savefig(p)
    plt.close(fig)
    return p


def chart_confusion(s):
    cm = np.array(s["ladder"][-1]["confusion_matrix"])
    fig, ax = plt.subplots(figsize=(5.2, 4.0), dpi=160)
    im = ax.imshow(cm, cmap="Blues")
    classes = ["常规档 (0)", "相对高薪 (1)"]
    ax.set_xticks([0, 1]); ax.set_xticklabels(classes, fontsize=10)
    ax.set_yticks([0, 1]); ax.set_yticklabels(classes, fontsize=10)
    ax.set_xlabel("预测类别", fontsize=10)
    ax.set_ylabel("真实类别", fontsize=10)
    ax.set_title("最终方案混淆矩阵（测试集 625 条）", fontsize=11, color=NAVY, pad=10)
    for i in range(2):
        for j in range(2):
            ax.text(j, i, str(cm[i, j]), ha="center", va="center", fontsize=16,
                    color="white" if cm[i, j] > cm.max() * 0.5 else NAVY, fontweight="bold")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    p = os.path.join(FIG, "confusion_matrix.png")
    fig.savefig(p)
    plt.close(fig)
    return p


def chart_audit():
    d = pd.read_csv(os.path.join(RES, "group_audit.csv"), encoding="utf-8-sig")
    d = d[d["审计维度"] == "city_tier"].copy()
    labels = [f"{r['子群体']}\n(n={int(r['样本数'])})" for _, r in d.iterrows()]
    fp = d["误报率FP"].values
    fn = d["漏报率FN"].values
    x = np.arange(len(labels))
    w = 0.3
    fig, ax = plt.subplots(figsize=(6.2, 3.6), dpi=160)
    ax.bar(x - w / 2, fp, w, label="误报率 FP", color=RED)
    ax.bar(x + w / 2, fn, w, label="漏报率 FN", color=GREEN)
    for i in range(len(labels)):
        ax.text(x[i] - w / 2, fp[i] + 0.01, f"{fp[i]:.3f}", ha="center", fontsize=9, color=RED)
        ax.text(x[i] + w / 2, fn[i] + 0.01, f"{fn[i]:.3f}", ha="center", fontsize=9, color=GREEN)
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=9)
    ax.set_ylim(0, 0.62)
    ax.set_ylabel("比率", fontsize=10)
    ax.set_title("分组审计：城市体量维度（非一线误报偏高）", fontsize=11, color=NAVY, pad=10)
    ax.legend(fontsize=9)
    ax.grid(axis="y", alpha=0.25, linestyle="--")
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    fig.tight_layout()
    p = os.path.join(FIG, "group_audit.png")
    fig.savefig(p)
    plt.close(fig)
    return p


def main():
    s = load()
    for fn in (chart_ladder, chart_confusion, chart_audit):
        p = fn(s) if fn is not chart_audit else fn()
        print("WROTE", p)


if __name__ == "__main__":
    main()
