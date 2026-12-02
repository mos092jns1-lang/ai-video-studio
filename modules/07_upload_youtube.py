#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
07_upload_youtube.py — الرفع والجدولة عبر YouTube Data API v3 (OAuth رسمي)
يدعم الجدول المتناوب: شورتس عمودي في وقتين مختلفين، وفيديو طويل وقت الذروة.

- أول تشغيل يفتح المتصفح لتمنح الإذن مرة واحدة (أو استخدم 03_oauth_setup.py) ويحفظ token.json محلياً
- يرفع الفيديو بصيغة قابلة للاستئناف، يضبط العنوان والوصف والوسوم واللغة
- يرفع الصورة المصغرة، ويجدول النشر publishAt بتوقيت القاهرة
- يوم شورتس:  --type short  --slot 1 أو 2   (13:00 ثم 20:30 افتراضياً)
- يوم طويل:   --type long                  (18:00 افتراضياً)

الاستخدام:
    python modules/07_upload_youtube.py --ep s01 --type short --slot 1
    python modules/07_upload_youtube.py --ep ep01 --type long
    python modules/07_upload_youtube.py --ep ep01 --now
"""

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

try:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload
except ImportError:
    sys.exit("ثبّت المتطلبات أولاً: pip install google-api-python-client google-auth-oauthlib")

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]


def load_config():
    root = Path(__file__).resolve().parent.parent
    return root, yaml.safe_load((root / "config.yaml").read_text(encoding="utf-8"))


def get_credentials(root):
    token = root / "token.json"
    secret = root / "client_secret.json"
    creds = None
    if token.exists():
        creds = Credentials.from_authorized_user_file(str(token), SCOPES)
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    if not creds or not creds.valid:
        if not secret.exists():
            sys.exit("ضع ملف client_secret.json في جذر المشروع أولاً (انظر README)"
                     "\nمهم: لا تشارك هذا الملف مع أي أحد ولا ترفعه إلى GitHub")
        flow = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES)
        creds = flow.run_local_server(port=0)
        token.write_text(creds.to_json(), encoding="utf-8")
        print("حُفظ التفويض محلياً في token.json")
    return creds


def compute_publish_at(root, cfg, vtype, slot):
    """يعيد وقت publishAt حسب نوع اليوم وفتحة الجدول، بتوقيت القاهرة."""
    pub = cfg["publish"]
    tz = ZoneInfo(pub["timezone"])
    local_now = datetime.now(tz)

    if vtype == "short":
        times = pub["shorts_times"]
        idx = (slot or 1) - 1
        if idx < 0 or idx >= len(times):
            sys.exit("رقم الفتحة يجب أن يكون بين 1 و %d" % len(times))
        hh_mm = times[idx]
    else:
        hh_mm = pub["long_time"]

    h, m = map(int, hh_mm.split(":"))
    dt = local_now.replace(hour=h, minute=m, second=0, microsecond=0)
    if dt <= local_now + timedelta(minutes=30):
        dt += timedelta(days=1)  # الوقت مرّ اليوم — نجدول لغداً
    return (dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            dt.strftime("%Y-%m-%d %H:%M") + " (" + pub["timezone"] + ")")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", required=True, help="معرف الحلقة مثل ep01 أو s01")
    ap.add_argument("--type", choices=["short", "long"], default="long")
    ap.add_argument("--slot", type=int, default=None,
                    help="فتحة الشورتس: 1 (13:00) أو 2 (20:30) — لليوم الشورتس فقط")
    ap.add_argument("--video", default=None, help="مسار الفيديو (افتراضي output/<ep>_final.mp4)")
    ap.add_argument("--thumb", default=None, help="مسار المصغرة (افتراضي output/<ep>_thumb1.png)")
    ap.add_argument("--schedule", default=None, help='وقت محلي يدوي مثل "18:00" (يتجاوز الجدول)')
    ap.add_argument("--now", action="store_true", help="رفع بدون جدولة (حتى تنشر يدوياً)")
    args = ap.parse_args()

    root, cfg = load_config()
    ep = args.ep
    if args.type == "short":
        video_path = Path(args.video) if args.video else root / "output" / ("%s_short_final.mp4" % ep)
    else:
        video_path = Path(args.video) if args.video else root / "output" / ("%s_final.mp4" % ep)
    thumb_path = Path(args.thumb) if args.thumb else root / "output" / ("%s_thumb1.png" % ep)
    seo_path = root / "data" / "episodes" / ("%s_seo.json" % ep)

    if not video_path.exists():
        sys.exit("الفيديو غير موجود: %s — شغّل وحدة الدمج أولاً" % video_path)
    if not seo_path.exists():
        sys.exit("حزمة SEO غير موجودة: %s — شغّل 06_seo_pack.py أولاً" % seo_path)
    seo = json.loads(seo_path.read_text(encoding="utf-8"))

    yt = build("youtube", "v3", credentials=get_credentials(root))

    status = {"privacyStatus": "public" if args.now else "private",
              "selfDeclaredMadeForKids": cfg["publish"]["made_for_kids"]}
    publish_at = None
    if not args.now:
        if args.schedule:
            pub = cfg["publish"]
            from zoneinfo import ZoneInfo as ZI
            tz = ZI(pub["timezone"])
            h, m = map(int, args.schedule.split(":"))
            dt = datetime.now(tz).replace(hour=h, minute=m, second=0, microsecond=0)
            if dt <= datetime.now(tz) + timedelta(minutes=30):
                dt += timedelta(days=1)
            publish_at = (dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                          dt.strftime("%Y-%m-%d %H:%M") + " (" + pub["timezone"] + ")")
        else:
            publish_at = compute_publish_at(root, cfg, args.type, args.slot)
        status["publishAt"] = publish_at[0]

    description = seo["description"]
    if args.type == "short" and "#Shorts" not in description:
        description = description.rstrip() + "\n\n#Shorts"

    body = {
        "snippet": {
            "title": seo["final_title"],
            "description": description,
            "tags": [t for t in seo["tags_string"].split(",") if t],
            "categoryId": str(cfg["publish"]["category_id"]),
            "defaultLanguage": cfg["publish"]["language"],
            "defaultAudioLanguage": cfg["publish"]["language"],
        },
        "status": status,
    }

    media = MediaFileUpload(str(video_path), chunksize=8 * 1024 * 1024,
                            resumable=True, mimetype="video/mp4")
    request = yt.videos().insert(part="snippet,status", body=body, media_body=media)

    print("بدء الرفع (قابل للاستئناف) — النوع: %s" %
          ("شورتس عمودي" if args.type == "short" else "فيديو طويل"))
    response = None
    while response is None:
        try:
            progress, response = request.next_chunk()
            if progress:
                print("  %.0f%%" % (progress.progress() * 100))
        except HttpError as e:
            reason = e.resp.reason if e.resp else str(e)
            print("خطأ API:", reason, "— سنعيد المحاولة بعد مهلة")
            import time
            time.sleep(30)
            request = yt.videos().insert(part="snippet,status", body=body, media_body=media)

    vid = response["id"]
    print("تم الرفع — رقم الفيديو:", vid, "— الرابط: https://youtu.be/" + vid)

    if thumb_path.exists():
        try:
            yt.thumbnails().set(videoId=vid,
                                media_body=MediaFileUpload(str(thumb_path))).execute()
            print("حُفظت الصورة المصغرة:", thumb_path.name)
        except HttpError as e:
            # الشورتس تختار إطارها تلقائياً — رفض المصغرة هنا غير حرج
            print("تنبيه: يوتيوب لم يقبل المصغرة (%s) — الشورتس تختار إطارها تلقائياً"
                  % str(e)[:120])
    else:
        print("تنبيه: لا توجد مصغرة في", str(thumb_path))

    if publish_at:
        print("جدولة النشر عند:", publish_at[1], "(UTC:", publish_at[0] + ")")
    print()
    print("=" * 60)
    print("خطوات أخيرة إلزامية في Studio قبل النشر:")
    print("  1) افتح: https://studio.youtube.com/video/" + vid + "/edit")
    print("  2) فعّل الإفصاح عن المحتوى الاصطناعي أو المعدل (Altered content)")
    print("  3) أضف الفيديو إلى قائمة تشغيل السلسلة وتحقق من المصغرة")
    print("  4) للشورتس: تأكد أن القصاص عمودي 9:16 وأن العرض لا يتجاوز 45 ثانية")
    print("  5) بعد النشر بيوم: سجل المشاهدات الأولى عبر 01_analyze_channel.py")


if __name__ == "__main__":
    main()
