# -*- coding: utf-8 -*-
"""从智联招聘网页前端公开搜索接口采集真实岗位卡片与完整 JD。

仅采集公开招聘信息（岗位名称、职责/要求原文、薪资、学历、经验、城市、
行业、技能标签、发布时间、岗位编号与详情页链接），不采集任何个人隐私、
HR 联系方式或登录态 Cookie。用于《大数据与人工智能》分类器课程实验。
"""
from __future__ import annotations

import argparse
import json
import os
import ssl
import sys
import time
import urllib.request
from datetime import datetime

API = "https://fe-api.zhaopin.com/c/i/search/positions"
HEADERS = {
    "Content-Type": "application/json",
    "origin": "https://www.zhaopin.com",
    "referer": "https://www.zhaopin.com/",
    "user-agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "accept": "application/json, text/plain, */*",
}
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

# 城市编码来自 fe-api.zhaopin.com/c/i/search/base/data
CITIES = {
    "北京": "530", "上海": "538", "广州": "763", "深圳": "765",
    "杭州": "653", "成都": "801", "武汉": "736", "西安": "854",
    "南京": "635", "沈阳": "599", "郑州": "719", "长沙": "749",
}
KEYWORDS = [
    "新媒体运营", "内容运营", "自媒体运营", "小红书运营",
    "短视频运营", "新媒体编辑", "公众号运营", "内容策划",
]


def post_search(keyword: str, city_code: str, page: int, retries: int = 4) -> dict:
    payload = {
        "S_SOU_FULL_INDEX": keyword,
        "S_SOU_WORK_CITY": city_code,
        "pageIndex": page,
        "pageSize": 20,
        "platform": 13,
        "version": "0.0.0",
        "eventScenario": "pcSearchedSouSearch",
        "anonymous": 1,
        "clickFilterBlackCompany": False,
    }
    req = urllib.request.Request(
        API, data=json.dumps(payload).encode("utf-8"), headers=HEADERS, method="POST"
    )
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=25, context=CTX) as resp:
                data = json.loads(resp.read().decode("utf-8", "replace"))
            if data.get("code") == 200:
                return data
            print(f"  [warn] code={data.get('code')} attempt={attempt+1}", flush=True)
        except Exception as exc:  # noqa: BLE001
            print(f"  [warn] {type(exc).__name__}: {str(exc)[:120]} attempt={attempt+1}", flush=True)
        time.sleep(1.5 * (attempt + 1))
    return {}


def flatten_card(item: dict, keyword: str, city_name: str) -> dict | None:
    """把智联原始岗位卡片压成扁平记录，保留完整 JD 原文与溯源。"""
    number = item.get("number") or ""
    name = item.get("name") or ""
    jd = item.get("jobDetailData") or {}
    position = jd.get("position") or {} if isinstance(jd, dict) else {}
    desc = position.get("desc") or {} if isinstance(position, dict) else {}
    desc_text = desc.get("description") or "" if isinstance(desc, dict) else ""
    if not number or not name:
        return None

    def labels(field: str) -> str:
        vals = item.get(field) or []
        if not isinstance(vals, list):
            return ""
        return "|".join(str(v.get("value") or v.get("name") or "") for v in vals if isinstance(v, dict) and (v.get("value") or v.get("name")))

    return {
        "sample_id": number,
        "job_title": name.strip(),
        "jd_text": desc_text.strip(),
        "salary_text": (item.get("salary60") or "").strip(),
        "salary_real": (item.get("salaryReal") or "").strip(),
        "education": (item.get("education") or "").strip(),
        "working_exp": (item.get("workingExp") or "").strip(),
        "work_city": (item.get("workCity") or city_name).strip(),
        "city_district": (item.get("cityDistrict") or "").strip(),
        "industry": (item.get("industryName") or "").strip(),
        "company_size": (item.get("companySize") or "").strip(),
        "company_property": (item.get("propertyName") or item.get("property") or "").strip(),
        "work_type": (item.get("workType") or "").strip(),
        "skill_tags": labels("jobSkillTags") or labels("skillLabel"),
        "sub_job_type": (item.get("subJobTypeLevelName") or "").strip(),
        "publish_time": (item.get("publishTime") or "").strip(),
        "first_publish_time": (item.get("firstPublishTime") or "").strip(),
        "search_keyword": keyword,
        "search_city": city_name,
        "source_url": (item.get("positionURL") or item.get("positionUrl") or "").strip(),
        "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="data/zhilian_raw.jsonl")
    parser.add_argument("--max-pages", type=int, default=6)
    parser.add_argument("--cities", default="北京,上海,广州,深圳,杭州,成都,武汉,西安,沈阳")
    parser.add_argument("--keywords", default="新媒体运营,内容运营,自媒体运营,小红书运营,短视频运营,新媒体编辑,公众号运营,内容策划")
    parser.add_argument("--sleep", type=float, default=0.35)
    args = parser.parse_args()

    cities = {k: CITIES[k] for k in args.cities.split(",") if k in CITIES}
    keywords = [k for k in args.keywords.split(",") if k]
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)

    seen: set[str] = set()
    total = 0
    blocked = 0
    with open(args.out, "w", encoding="utf-8") as fout:
        for city_name, city_code in cities.items():
            for kw in keywords:
                for page in range(1, args.max_pages + 1):
                    resp = post_search(kw, city_code, page)
                    data = resp.get("data") or {}
                    items = data.get("list") or []
                    if data.get("isVerification") == 1:
                        blocked += 1
                        print(f"[BLOCK] {city_name}/{kw}/p{page} verification", flush=True)
                        time.sleep(5)
                        continue
                    if not items:
                        break
                    new_cnt = 0
                    for item in items:
                        rec = flatten_card(item, kw, city_name)
                        if not rec or rec["sample_id"] in seen:
                            continue
                        seen.add(rec["sample_id"])
                        fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
                        new_cnt += 1
                        total += 1
                    fout.flush()
                    print(f"[{total:5d}] {city_name}({city_code}) {kw} p{page}: +{new_cnt}/{len(items)}", flush=True)
                    if data.get("isEndPage"):
                        break
                    time.sleep(args.sleep)
    print(f"DONE total={total} unique={len(seen)} blocked={blocked} -> {args.out}", flush=True)


if __name__ == "__main__":
    main()
