#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI HOT 日报生成器 — 直接循环日期，不依赖列表接口（避免第三方接口挂了丢历史）。"""
import json, os, subprocess, sys
from datetime import datetime, timezone, timedelta

UA         = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
API_DAILY  = "https://aihot.virxact.com/api/public/daily"
OUT        = os.path.join(os.path.dirname(__file__), "dist", "index.html")
TEMPLATE   = os.path.join(os.path.dirname(__file__), "shell_template.html")

def fetch(url):
    p = subprocess.run(["curl", "-sH", f"User-Agent: {UA}", url],
                       capture_output=True, text=True, timeout=60)
    try: return json.loads(p.stdout)
    except: return None

def main():
    # Build date list from today back 70 days
    bj_today = datetime.now(timezone(timedelta(hours=8)))
    all_dates = [(bj_today - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(70)]

    print(f"📅 将从 {all_dates[-1]} 到今天，逐日抓取 {len(all_dates)} 天…")

    # Load analysis
    analysis_path = os.path.join(os.path.dirname(__file__), "analysis.json")
    analysis_data = {}
    if os.path.exists(analysis_path):
        with open(analysis_path, "r", encoding="utf-8") as f:
            analysis_data = json.load(f)
        print(f"📝 已加载解读文件：{len(analysis_data)} 天")
    else:
        print("📝 未找到解读文件，跳过")

    # Fetch each day
    data_map = {}
    for i, d in enumerate(all_dates, 1):
        raw = fetch(f"{API_DAILY}/{d}")
        if raw and raw.get("sections"):
            data_map[d] = raw
            total = sum(len(s["items"]) for s in raw["sections"])
            print(f"  [{i}/{len(all_dates)}] {d}  ✓  {total} 条")
        else:
            print(f"  [{i}/{len(all_dates)}] {d}  — 无数据")

    if not data_map:
        print("❌ 未拉到任何日报数据"); sys.exit(1)

    available = sorted(data_map.keys(), reverse=True)

    with open(TEMPLATE, "r", encoding="utf-8") as f:
        html = f.read()

    html = html.replace('<script id="newsData"></script>',
                        f'<script id="newsData">{json.dumps(data_map, ensure_ascii=False)}</script>')
    html = html.replace('<script id="datesList"></script>',
                        f'<script id="datesList">{json.dumps(available, ensure_ascii=False)}</script>')
    html = html.replace('<script id="analysisData"></script>',
                        f'<script id="analysisData">{json.dumps(analysis_data, ensure_ascii=False)}</script>')

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)

    total_items = sum(sum(len(s["items"]) for s in v["sections"]) for v in data_map.values())
    print(f"\n✅ 已生成：{OUT}")
    print(f"   文件大小：{len(html)} 字节")
    print(f"   日期范围：{available[-1]} ~ {available[0]}")
    print(f"   共 {len(available)} 期，累计 {total_items} 条")

if __name__ == "__main__":
    main()
