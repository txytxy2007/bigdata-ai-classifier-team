# -*- coding: utf-8 -*-
"""生成面向外部读者的单文件作品集静态网页 portfolio.html（进阶加分项）。

包含：项目概览、零泄漏设计、三档对照与图表、分组审计，以及基于真实测试集
20 条匿名样本的交互演示（先看发布前字段 → 再看模型建议 → 揭晓标准答案）。
"""
from __future__ import annotations

import base64
import html
import json
import os

import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(BASE, "results")


def b64_img(name: str) -> str:
    p = os.path.join(RES, "figures", name)
    if not os.path.exists(p):
        return ""
    with open(p, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")


def main() -> None:
    with open(os.path.join(RES, "metrics_summary.json"), encoding="utf-8") as f:
        s = json.load(f)
    lad = s["ladder"]
    cs, li, sp, stab = s["clean_stats"], s["label_info"], s["split"], s["stability"]
    blind = pd.read_csv(os.path.join(RES, "blind_test_20_template.csv"), encoding="utf-8-sig")
    samples = []
    for _, r in blind.iterrows():
        samples.append({
            "id": r["sample_id"],
            "title": str(r["job_title"]),
            "edu": r["education"], "exp": r["working_exp"], "city": r["work_city"],
            "industry": r["industry"], "size": r["company_size"], "skills": str(r["skill_tags"]),
            "jd": str(r["jd_text"])[:420],
            "prob": float(r["模型建议(相对高薪概率)"]),
            "label": int(r["标准答案(判分后揭晓)"]),
        })
    samples_json = json.dumps(samples, ensure_ascii=False).replace("</", "<\\/")

    ladder_rows = "".join(
        f"<tr><td>{html.escape(r['方案档位'])}</td><td>{r['threshold']}</td>"
        f"<td>{r['precision']:.4f}</td><td>{r['recall']:.4f}</td>"
        f"<td><b>{r['macro_f1']:.4f}</b></td><td>{r['正例命中']}</td></tr>"
        for r in lad
    )
    cm = lad[-1]["confusion_matrix"]

    page = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>智联「新媒体运营」岗位相对高薪识别分类器 · 作品集</title>
<style>
:root{{--navy:#1f4e79;--blue:#4a90d9;--bg:#f7f9fc;--card:#fff;--ink:#1e2a38;--muted:#5b6b7c;--line:#dfe6ee;--accent:#e67e22;--red:#c0392b;--green:#27ae60}}
*{{box-sizing:border-box}}body{{margin:0;font:15px/1.7 "Microsoft YaHei","PingFang SC",sans-serif;background:var(--bg);color:var(--ink)}}
.wrap{{max-width:1080px;margin:auto;padding:0 24px}}
header{{background:linear-gradient(135deg,#1f4e79,#2f6fa8);color:#fff;padding:48px 0 40px}}
header h1{{margin:0 0 10px;font-size:30px}}header p{{margin:6px 0;opacity:.92}}
.badges{{display:flex;gap:10px;flex-wrap:wrap;margin-top:18px}}
.badge{{background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.32);padding:4px 12px;border-radius:16px;font-size:13px}}
section{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:24px 28px;margin:22px 0;box-shadow:0 2px 10px rgba(31,78,121,.05)}}
h2{{color:var(--navy);font-size:21px;margin:0 0 12px;border-left:4px solid var(--blue);padding-left:12px}}
h3{{color:var(--navy);font-size:16px;margin:18px 0 8px}}
table{{width:100%;border-collapse:collapse;font-size:14px;margin:10px 0}}
th,td{{border:1px solid var(--line);padding:8px 10px;text-align:center}}
th{{background:var(--navy);color:#fff}}
tr:nth-child(even){{background:#f4f8fc}}
code{{background:#eef3f8;padding:2px 6px;border-radius:4px;font-size:13px;color:#0b4a7a;word-break:break-all}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:18px}}
@media(max-width:760px){{.grid{{grid-template-columns:1fr}}}}
figure{{margin:10px 0}}figure img{{width:100%;border:1px solid var(--line);border-radius:8px}}
figcaption{{font-size:12px;color:var(--muted);text-align:center;margin-top:4px}}
.note{{background:#fff8f0;border-left:4px solid var(--accent);padding:10px 14px;border-radius:6px;font-size:13.5px}}
.kpi{{display:flex;gap:14px;flex-wrap:wrap;margin:12px 0}}
.kpi div{{flex:1;min-width:150px;background:#f0f6fc;border:1px solid #d6e6f5;border-radius:8px;padding:12px;text-align:center}}
.kpi b{{display:block;font-size:24px;color:var(--navy)}}.kpi span{{font-size:12px;color:var(--muted)}}
.demo{{border:1px solid var(--line);border-radius:10px;padding:18px;background:#fbfdff}}
.demo .card{{background:#fff;border:1px solid var(--line);border-radius:8px;padding:14px;margin:12px 0}}
.demo .jd{{color:var(--muted);font-size:13px;max-height:110px;overflow:auto;background:#f7f9fc;padding:8px;border-radius:6px}}
.btn{{border:none;border-radius:6px;padding:7px 14px;margin:4px 6px 4px 0;cursor:pointer;font-size:13px;color:#fff}}
.btn1{{background:var(--blue)}}.btn2{{background:var(--accent)}}.btn3{{background:var(--green)}}
.verdict{{display:none;margin-top:10px;padding:10px;border-radius:6px;font-size:14px}}
footer{{text-align:center;color:var(--muted);font-size:12px;padding:30px 0}}
.tag{{display:inline-block;background:#eaf2fb;color:var(--navy);border-radius:4px;padding:1px 7px;font-size:12px;margin:2px}}
</style></head><body>
<header><div class="wrap">
<h1>智联「新媒体运营」岗位相对高薪识别分类器</h1>
<p>《大数据与人工智能》课程实践 · 2 人小组 · 对标岗位：新媒体运营 · 真实公开数据 · 零目标泄漏</p>
<div class="badges"><span class="badge">智联招聘真实数据</span><span class="badge">清洗去重 {cs['清洗去重后有效样本']} 条</span>
<span class="badge">时间切分锁死测试集 {sp['test']} 条</span><span class="badge">一键复现 · 种子 {s['seed']}</span></div>
</div></header>
<div class="wrap">

<section><h2>这个作品解决什么问题？</h2>
<p>新媒体运营求职者在海量招聘信息中难以判断一个岗位是否真正处于「相对高薪档」。本作品用智联招聘上
<b>{cs['原始采集条数']} 条真实公开岗位</b>，清洗去重后得到 <b>{cs['清洗去重后有效样本']} 条</b>有效样本，
训练一个<b>投递前</b>可用的初筛分类器：只看岗位公开描述与要求，输出「相对同城同经验中位薪 ≥1.20 倍」的概率，帮助减少盲目海投。</p>
<div class="kpi">
<div><b>{cs['清洗去重后有效样本']}</b><span>清洗去重后有效岗位</span></div>
<div><b>{li['正例(相对高薪)']}</b><span>相对高薪正例（{li['正例占比']*100:.1f}%）</span></div>
<div><b>{lad[-1]['macro_f1']:.4f}</b><span>最终方案 Macro-F1</span></div>
<div><b>{lad[-1]['recall']:.4f}</b><span>召回率（保 Recall 取舍）</span></div>
</div>
<div class="note"><b>诚实声明</b>：模型输出的是「历史相似岗位的相对薪资信号」，<b>不是因果规律</b>，不得作为定薪或录用依据；最终决策必须人工核验公司背景、职责真实性与面试反馈。</div>
</section>

<section><h2>数据来源与零目标泄漏设计</h2>
<p>数据取自智联招聘网页前端公开检索接口（匿名、免登录、不含任何 Cookie 或账号态），覆盖 9 个城市 × 8 个新媒体运营岗位族关键词；
采集于 {s['collect_date']}，剔除发布不满 {s['observe_window_days']} 天的新岗位（稳定观察窗），按岗位编号与 JD 哈希双重去重。</p>
<table><tr><th>类别</th><th>字段</th><th>获取时间点</th><th>是否入模</th></tr>
<tr><td>输入特征 X</td><td>岗位名称、JD 原文、学历、经验、城市、行业、公司规模/性质、技能标签、职级词、职责关键词、发布月份</td><td>发布前可得</td><td>✅ 允许</td></tr>
<tr><td>标签依据 y</td><td>薪资原文、月薪中值、同城同经验组中位薪、相对倍率、相对高薪标签</td><td>标签侧（仅打标/归因）</td><td>❌ 严禁入模</td></tr>
<tr><td>切分/分组</td><td>发布时间、公司编号前缀</td><td>采集时</td><td>❌ 不入模</td></tr></table>
<p style="font-size:13px;color:var(--muted)">相对打标公式：月薪中值 ÷ 同(城市×经验组)中位薪 ≥ 1.20 判为「相对高薪」，避免用绝对薪资跨城市打标导致模型只学到「谁在一线城市」。JD 原文经正则扫描，手机号/邮箱/QQ/微信/座机命中 0 条。</p>
</section>

<section><h2>防泄漏切分与三档阶梯对照</h2>
<p>按发布时间切分：开发集 <b>{sp['dev']} 条</b>（特征拟合、调参、选阈值均在此完成）｜ 锁死测试集 <b>{sp['test']} 条</b>（切分日 {sp['cut_time']}，定稿后只评一次）。
开发集内用 5 折 GroupKFold（按公司分组）估计稳定性，预处理仅在训练集拟合。</p>
<table><tr><th>方案档位</th><th>阈值</th><th>Precision</th><th>Recall</th><th>Macro-F1</th><th>命中(TP/正例)</th></tr>{ladder_rows}</table>
<div class="grid">
<figure><img src="{b64_img('ladder_comparison.png')}"><figcaption>三档阶梯对照：P / R / Macro-F1</figcaption></figure>
<figure><img src="{b64_img('confusion_matrix.png')}"><figcaption>最终方案混淆矩阵：TN={cm[0][0]}, FP={cm[0][1]}, FN={cm[1][0]}, TP={cm[1][1]}</figcaption></figure>
</div>
<p style="font-size:13px;color:var(--muted)">5 折稳定性：上下文+文本 {stab['context_text_5fold_macro_f1_mean']} ± {stab['context_text_5fold_macro_f1_std']}；
文本相对仅上下文增益 +{lad[-1]['macro_f1']-lad[2]['macro_f1']:.4f} 落在标准差内，<b>不夸大波动</b>。
业务取舍：漏掉真高薪岗位代价高于多推荐一条常规岗位，故阈值 {s['decision_threshold']} 优先保 Recall。</p>
</section>

<section><h2>分组算法审计与边界</h2>
<p>对比不同城市体量、经验档子群体的误报率与漏报率，核查系统性偏倚：</p>
<figure><img src="{b64_img('group_audit.png')}" style="max-width:640px"><figcaption>城市体量维度：非一线城市误报率明显偏高（0.4331 vs 0.3366）</figcaption></figure>
<p style="font-size:13.5px">发现：① 非一线城市组内中位薪较低，职级词稍强即被判高薪，误报率偏高 +0.0965；
② 1-3 年经验档漏报率 0.494 最高，近半真高薪未识别。这些子群体在使用时应优先人工复核。
未观测因素包括企业薪资预算/融资、面试议价、提成与年终奖、急招程度；公开搜索存在采样与幸存者偏差。</p>
</section>

<section><h2>🎯 交互演示：亲自体验「发布前初筛」</h2>
<p>下面是锁死测试集中 <b>20 条真实匿名岗位</b>（已隐藏薪资、标签与溯源）。先只看发布前字段自己判断，再依次点击「看模型建议」与「揭晓答案」，感受模型能力与边界。</p>
<div class="demo">
<div style="margin-bottom:10px"><span class="tag">样本 <b id="idx">1</b> / 20</span>
<button class="btn btn1" onclick="prev()">上一条</button><button class="btn btn1" onclick="next()">下一条</button>
<button class="btn btn2" onclick="showModel()">看模型建议</button><button class="btn btn3" onclick="showAnswer()">揭晓答案</button></div>
<div class="card" id="card"></div>
</div>
</section>

<section><h2>一键复现与文件索引</h2>
<p>在仓库根目录运行：<br><code>C:\\Users\\30214\\AppData\\Local\\Programs\\Python\\Python312\\python.exe scripts/run_eval.py</code></p>
<p style="font-size:13.5px">核心文件：<code>DATA_CARD.md</code>（字段时间点/防泄漏核心表）、<code>MODEL_CARD.md</code>（三档对照/审计/边界）、
<code>README.md</code>（复现命令）、<code>评测与审计报告.pdf</code>、<code>12月31日汇报演示文稿.pptx</code>、
<code>scripts/collect_zhilian.py</code>（真实采集）、<code>scripts/predict.py</code>（单条岗位预测演示）、
<code>results/</code>（全部结果表与盲测凭证）。</p>
</section>

<footer>《大数据与人工智能》课程作业 · 数据来自智联招聘公开岗位 · 所有指标由 run_eval.py 在真实数据上实算 · 严禁将预测信号当作因果结论</footer>
</div>
<script>
const DATA = {samples_json};
let cur = 0, seenModel = false, seenAnswer = false;
function esc(s){{return String(s).replace(/[&<>"]/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c]))}}
function render(){{
  const d = DATA[cur]; seenModel = false; seenAnswer = false;
  document.getElementById('idx').textContent = cur+1;
  let h = `<div><b>${{esc(d.title)}}</b> <span class="tag">${{esc(d.city)}}</span> <span class="tag">${{esc(d.edu)}}</span> <span class="tag">${{esc(d.exp)}}</span> <span class="tag">${{esc(d.size)}}</span></div>`;
  h += `<div style="font-size:13px;color:var(--muted);margin:6px 0">行业：${{esc(d.industry)}} ｜ 技能：${{esc(d.skills||'—')}}</div>`;
  h += `<div class="jd"><b>岗位职责/要求（发布前原文摘录）：</b><br>${{esc(d.jd)}}</div>`;
  h += `<div id="verdict" class="verdict"></div>`;
  document.getElementById('card').innerHTML = h;
}}
function showModel(){{
  const d = DATA[cur], v = document.getElementById('verdict');
  seenModel = true;
  v.style.display='block'; v.style.background='#eef5fc'; v.style.color='#1f4e79';
  v.innerHTML = `<b>模型建议</b>：相对高薪概率 <b>${{(d.prob*100).toFixed(1)}}%</b>（决策阈值 26%，判定为 <b>${{d.prob>=0.26?'相对高薪档':'常规档'}}</b>）`;
  if (seenAnswer) appendAnswer();
}}
function showAnswer(){{
  const d = DATA[cur], v = document.getElementById('verdict');
  seenAnswer = true;
  v.style.display='block';
  if (seenModel) appendAnswer();
  else {{v.style.background='#f0fbf4';v.style.color='#1b7a45';v.innerHTML=`<b>标准答案</b>：${{d.label?'相对高薪档':'常规档'}}（先独立判断再看模型建议，效果更好哦）`;}}
}}
function appendAnswer(){{
  const d = DATA[cur], v = document.getElementById('verdict');
  const hit = (d.prob>=0.26?1:0)===d.label;
  v.style.background = hit?'#f0fbf4':'#fdf2f2'; v.style.color = hit?'#1b7a45':'#b0392b';
  v.innerHTML += `<br><b>标准答案</b>：${{d.label?'相对高薪档':'常规档'}} → 模型${{hit?'判断正确 ✓':'判断有误 ✗'}}（须人工复核，勿盲信）`;
}}
function prev(){{cur=(cur+19)%20;render()}}function next(){{cur=(cur+1)%20;render()}}
render();
</script></body></html>"""
    out = os.path.join(BASE, "portfolio.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print("WROTE", out, len(page), "chars")


if __name__ == "__main__":
    main()
