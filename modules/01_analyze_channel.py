#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
01_analyze_channel.py — فحص القناة الحالية وتحديد النمط الأعلى أداءً
يعتمد YouTube Data API v3 بمفتاح API عادي فقط (بدون OAuth).

الاستخدام:
    python modules/01_analyze_channel.py --url "https://www.youtube.com/@handle" --api-key XXXX
    python modules/01_analyze_channel.py --handle "@handle" --api-key XXXX
    python modules/01_analyze_channel.py --id UCxxxxxxxx --api-key XXXX
"""

import argparse
import json
import os
import re
import statistics
import sys
from pathlib import Path

try:
    from googleapiclient.discovery import build
except ImportError:
    sys.exit("ثبّت المتطلبات أولاً: pip install google-api-python-client")

MAX_RESULTS = 50


def parse_channel_input(args):
    """يستخرج معرف القناة أو الاسم المختصر من المدخلات."""
    if args.id:
        return {"type": "id", "value": args.id}
    raw = args.url or args.handle or ""
    m = re.search(r"channel/(UC[\w-]{10,})", raw)
    if m:
        return {"type": "id", "value": m.group(1)}
    m = re.search(r"@([\w.\-]+)", raw)
    if m:
        return {"type": "handle", "value": "@" + m.group(1)}
    m = re.search(r"(?:user|c)/([\w.\-]+)", raw)
    if m:
        return {"type": "handle", "value": m.group(1)}
    if raw.strip().startswith("@") or raw.strip():
        return {"type": "handle", "value": raw.strip() if raw.strip().startswith("@") else "@" + raw.strip()}
    sys.exit("أدخل رابط القناة أو الاسم المختصر: --url أو --handle أو --id")


def resolve_channel(yt, ref):
    """يجلب بيانات القناة الأساسية من المعرف أو الاسم المختصر."""
    if ref["type"] == "id":
        resp = yt.channels().list(part="snippet,statistics,contentDetails", id=ref["value"]).execute()
    else:
        resp = yt.channels().list(part="snippet,statistics,contentDetails", forHandle=ref["value"]).execute()
    items = resp.get("items", [])
    if not items:
        sys.exit("لم يتم العثور على القناة — تأكد من الرابط أو الاسم المختصر")
    ch = items[0]
    return {
        "channel_id": ch["id"],
        "title": ch["snippet"]["title"],
        "handle": ch["snippet"].get("customUrl", ""),
        "subscribers": ch["statistics"].get("subscriberCount", 0),
        "total_videos": ch["statistics"].get("videoCount", 0),
        "total_views": ch["statistics"].get("viewCount", 0),
        "uploads_playlist": ch["contentDetails"]["relatedPlaylists"]["uploads"],
    }


def get_video_ids(yt, playlist_id, max_videos):
    ids = []
    page_token = None
    while len(ids) < max_videos:
        resp = yt.playlistItems().list(
            part="contentDetails", playlistId=playlist_id,
            maxResults=min(MAX_RESULTS, max_videos - len(ids)), pageToken=page_token,
        ).execute()
        for it in resp.get("items", []):
            ids.append(it["contentDetails"]["videoId"])
        page_token = resp.get("nextPageToken")
        if not page_token:
            break
    return ids


def parse_duration(iso):
    """يحوّل صيغة ISO8601 مثل PT4M32S إلى ثوانٍ."""
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    h, mi, s = (int(x) if x else 0 for x in m.groups())
    return h * 3600 + mi * 60 + s


def collect_videos(yt, ids):
    videos = []
    for i in range(0, len(ids), MAX_RESULTS):
        chunk = ids[i:i + MAX_RESULTS]
        resp = yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(chunk)).execute()
        for v in resp.get("items", []):
            st = v.get("statistics", {})
            views = int(st.get("viewCount", 0))
            likes = int(st.get("likeCount", 0))
            comments = int(st.get("commentCount", 0))
            videos.append({
                "video_id": v["id"],
                "title": v["snippet"]["title"],
                "published_at": v["snippet"]["publishedAt"][:10],
                "duration_seconds": parse_duration(v["contentDetails"].get("duration", "")),
                "views": views,
                "likes": likes,
                "comments": comments,
                "engagement_rate": round((likes + comments) / views, 4) if views else 0.0,
            })
    return videos


def build_report(channel, videos):
    views = [v["views"] for v in videos]
    durs = [v["duration_seconds"] for v in videos]
    eng = [v["engagement_rate"] for v in videos]
    top = sorted(videos, key=lambda v: v["views"], reverse=True)[:5]
    return {
        "channel": channel,
        "analyzed_videos": len(videos),
        "avg_views": round(statistics.mean(views)) if views else 0,
        "median_views": round(statistics.median(views)) if views else 0,
        "avg_duration_seconds": round(statistics.mean(durs)) if durs else 0,
        "avg_engagement_rate": round(statistics.mean(eng), 4) if eng else 0,
        "top_5_by_views": top,
        "all_titles": [{"title": v["title"], "views": v["views"]} for v in videos],
    }


def print_report(rep):
    ch = rep["channel"]
    print("=" * 60)
    print("تقرير فحص القناة:", ch["title"])
    print("=" * 60)
    print("المشتركون:", ch["subscribers"], "| عدد الفيديوهات:", ch["total_videos"])
    print("متوسط المشاهدات (آخر %d فيديو): %s" % (rep["analyzed_videos"], rep["avg_views"]))
    print("الوسيط:", rep["median_views"], "| متوسط المدة (ثانية):", rep["avg_duration_seconds"])
    print("متوسط نسبة التفاعل:", rep["avg_engagement_rate"])
    print("\nأعلى 5 فيديوهات أداءً:")
    for v in rep["top_5_by_views"]:
        print("  - [%s مشاهدة | %s ثانية] %s" % (v["views"], v["duration_seconds"], v["title"]))
    print("\nملاحظة للنموذج: اقرأ عناوين أعلى الفيديوهات وحدد النمط المشترك")
    print("(النوع، المدة، أسلوب العنوان) ثم ثبّت عليه في الحلقات القادمة.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", help="رابط القناة الكامل")
    ap.add_argument("--handle", help="الاسم المختصر مثل @mychannel")
    ap.add_argument("--id", help="معرف القناة UC...")
    ap.add_argument("--api-key", default=os.environ.get("YT_API_KEY", ""), help="مفتاح YouTube Data API")
    ap.add_argument("--max", type=int, default=20, help="عدد آخر الفيديوهات المفحوصة")
    ap.add_argument("--out", default="data/analysis_report.json")
    args = ap.parse_args()

    if not args.api_key:
        sys.exit("مرر المفتاح: --api-key XXXX أو ضع متغير البيئة YT_API_KEY")

    yt = build("youtube", "v3", developerKey=args.api_key)
    ref = parse_channel_input(args)
    channel = resolve_channel(yt, ref)
    ids = get_video_ids(yt, channel["uploads_playlist"], args.max)
    videos = collect_videos(yt, ids)
    rep = build_report(channel, videos)
    print_report(rep)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nحُفظ التقرير في:", str(out))


if __name__ == "__main__":
    main()
