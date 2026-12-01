#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
03_oauth_setup.py — ربط القناة بالـ API (OAuth) والتحقق منها — يُشغَّل مرة واحدة
- يقرأ client_secret.json من جذر المشروع (ملف الصلاحيات الذي حمّلته من Google Cloud)
- يفتح نافذة موافقة Google في متصفحك: تسجل الدخول بحساب القناة وتمنح الإذن
- يحفظ token.json محلياً على جهازك فقط (لا يُرفع ولا يُشارك أبداً)
- يتحقق من التفويض بجلب بيانات القناة المرتبطة ويطبعها

الاستخدام:
    python modules/03_oauth_setup.py            # التفويض الكامل + التحقق
    python modules/03_oauth_setup.py --check    # فحص توكن قائم فقط بدون فتح متصفح
"""

import argparse
import sys
from pathlib import Path

try:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
except ImportError:
    sys.exit("ثبّت المتطلبات أولاً: pip install google-api-python-client google-auth-oauthlib")

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="فحص توكن قائم فقط")
    args = ap.parse_args()

    root = Path(__file__).resolve().parent.parent
    secret = root / "client_secret.json"
    token = root / "token.json"

    if not secret.exists():
        sys.exit(
            "ملف client_secret.json غير موجود في جذر المشروع.\n"
            "انسخ ملف الصلاحيات الذي حمّلته من Google Cloud باسم client_secret.json "
            "إلى جذر المشروع (بجانب config.yaml).\n"
            "تنبيه أمان: هذا الملف لا يُرفع إلى GitHub ولا يُشارك مع أي أحد."
        )

    creds = None
    if token.exists():
        creds = Credentials.from_authorized_user_file(str(token), SCOPES)
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())

    if not creds or not creds.valid:
        if args.check:
            sys.exit("لا يوجد توكن صالح. شغّل: python modules/03_oauth_setup.py (بدون --check)")
        print("ستفتح الآن نافذة موافقة Google في متصفحك الافتراضي...")
        print("  1) سجّل الدخول بحساب يوتيوب الذي تريد النشر منه (حساب القناة الجديدة).")
        print("  2) إن ظهرت رسالة 'لم يُتحقق من التطبيق' اختر: Advanced ثم Go to ... (unsafe)")
        print("     — هذا طبيعي لتطبيقك الخاص وسيقصر على مشروعك أنت فقط.")
        print("  3) فعّل الخيارين: إدارة فيديوهاتك + إدارة حسابك على يوتيوب، ثم Continue.")
        flow = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES)
        creds = flow.run_local_server(port=0, prompt="consent")
        token.write_text(creds.to_json(), encoding="utf-8")
        print("حُفظ التفويض محلياً في token.json — لن تحتاج تكرار هذه الخطوة")

    yt = build("youtube", "v3", credentials=creds)
    resp = yt.channels().list(part="snippet,statistics,contentDetails", mine=True).execute()
    items = resp.get("items", [])
    if not items:
        sys.exit(
            "الحساب متصل لكن لا توجد قناة يوتيوب عليه بعد.\n"
            "أنشئ القناة أولاً من youtube.com ثم أعد التشغيل (الخطوات في README والدليل)."
        )

    ch = items[0]
    sn = ch["snippet"]
    st = ch.get("statistics", {})
    print()
    print("=" * 60)
    print("تم الربط بنجاح — القناة المرتبطة:")
    print("  الاسم     :", sn.get("title"))
    print("  المعرف    :", ch.get("id"))
    print("  المخصص    :", "@" + sn.get("customUrl", "-").lstrip("@") if sn.get("customUrl") else "-")
    print("  المشتركون :", st.get("subscriberCount", "0"))
    print("  الفيديوهات:", st.get("videoCount", "0"))
    print("=" * 60)
    print("النظام جاهز للرفع والجدولة عبر 07_upload_youtube.py")


if __name__ == "__main__":
    main()
