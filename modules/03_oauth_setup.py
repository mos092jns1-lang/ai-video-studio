#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
03_oauth_setup.py — ربط القناة بالـ API (OAuth) والتحقق منها — يُشغَّل مرة واحدة
- يقرأ client_secret.json من جذر المشروع (ملف الصلاحيات الذي حمّلته من Google Cloud)
- يحفظ token.json محلياً على جهازك فقط (لا يُرفع ولا يُشارك أبداً)
- يتحقق من التفويض بجلب بيانات القناة المرتبطة ويطبعها

ثلاث طرق حسب مكان التشغيل:
    python modules/03_oauth_setup.py                     # محلي: نافذة متصفح تلقائية
    python modules/03_oauth_setup.py --url               # سيرفر/بدون متصفح: طباعة رابط الموافقة
    python modules/03_oauth_setup.py --code "4/0A..."     # بعد الموافقة: تحويل الكود وحفظ التوكن
    python modules/03_oauth_setup.py --check              # فحص توكن قائم فقط

ملاحظة للطريقة الثانية (--url): افتح الرابط على أي جهاز، سجّل الدخول بحساب القناة
ووافق. Google سيحولك إلى صفحة localhost لن تفتح — هذا طبيعي 100%؛ انسخ الكود
من شريط العنوان (أو الرابط كله) ومرره لـ --code.
"""

import argparse
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

try:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import Flow, InstalledAppFlow
    from googleapiclient.discovery import build
except ImportError:
    sys.exit("ثبّت المتطلبات أولاً: pip install google-api-python-client google-auth-oauthlib")

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]


def load_token(token_path):
    if not token_path.exists():
        return None
    creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    return creds


def verify_channel(creds):
    """جلب بيانات القناة المرتبطة والتأكد أن التفويض يعمل فعلياً."""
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
    custom = sn.get("customUrl")
    print("  المخصص    :", "@" + custom.lstrip("@") if custom else "-")
    print("  المشتركون :", st.get("subscriberCount", "0"))
    print("  الفيديوهات:", st.get("videoCount", "0"))
    print("=" * 60)
    print("النظام جاهز للرفع والجدولة عبر 07_upload_youtube.py")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="فحص توكن قائم فقط")
    ap.add_argument("--url", action="store_true",
                    help="طباعة رابط الموافقة (للسيرفرات والأجهزة بدون متصفح)")
    ap.add_argument("--code", default=None,
                    help="كود التفويض بعد فتح الرابط والموافقة — الكود أو رابط localhost كاملاً")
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

    # 1) --url : طباعة رابط الموافقة فقط (سيرفر بدون متصفح)
    if args.url:
        flow = Flow.from_client_secrets_file(str(secret), SCOPES,
                                             redirect_uri="http://localhost")
        auth_url, _ = flow.authorization_url(access_type="offline", prompt="consent")
        # PKCE: نحفظ code_verifier لاستخدامه في تشغيلة --code المنفصلة
        # (بدون هذا يفشل التحويل لأن كل تشغيلة تولد verifier مختلفاً)
        verifier_path = root / ".oauth_code_verifier.txt"
        if getattr(flow, "code_verifier", None):
            verifier_path.write_text(flow.code_verifier, encoding="utf-8")
        print("افتح الرابط التالي في المتصفح على أي جهاز:")
        print()
        print(auth_url)
        print()
        print("1) سجّل الدخول بحساب القناة ووافق على الخيارين.")
        print("2) إن ظهرت رسالة 'لم يُتحقق من التطبيق': Advanced ثم Go to ... (unsafe) —")
        print("   طبيعي تماماً لتطبيقك الخاص، وصلاحياته على مشروعك أنت فقط.")
        print("3) بعد الموافقة سينقلك Google إلى صفحة localhost لن تفتح — عادي تماماً.")
        print("4) انسخ الكود من شريط العنوان (أو الرابط كاملاً) ثم شغّل:")
        print('   python modules/03_oauth_setup.py --code "الكود-هنا"')
        return

    creds = load_token(token)

    # 2) --code : تحويل كود الموافقة إلى توكن دائم (بعد --url)
    if args.code:
        code = args.code.strip().strip('"').strip("'")
        if "code=" in code:  # المستخدم لصق رابط localhost كاملاً
            code = parse_qs(urlparse(code).query).get("code", [None])[0] or code
        # PKCE: نعيد استخدام code_verifier الذي حفظته تشغيلة --url
        verifier_path = root / ".oauth_code_verifier.txt"
        verifier = (verifier_path.read_text(encoding="utf-8").strip()
                    if verifier_path.exists() else None)
        kw = {"redirect_uri": "http://localhost"}
        if verifier:
            kw["code_verifier"] = verifier
        else:
            kw["autogenerate_code_verifier"] = False
        try:
            try:
                flow = Flow.from_client_secrets_file(str(secret), SCOPES, **kw)
            except TypeError:
                # إصدار أقدم من google-auth-oauthlib لا يعرف بارامترات PKCE
                flow = Flow.from_client_secrets_file(str(secret), SCOPES,
                                                     redirect_uri="http://localhost")
            flow.fetch_token(code=code)
            creds = flow.credentials
        except Exception as e:  # noqa: BLE001
            sys.exit("فشل تحويل كود التفويض (%s)\nتأكد من نسخ الكود كاملاً كما هو،"
                     " ومن أنه لم يمرّ على استخدام سابق — وإن استمر الخطأ افتح"
                     " الرابط من جديد بـ --url." % str(e)[:200])
        token.write_text(creds.to_json(), encoding="utf-8")
        try:
            verifier_path.unlink()
        except OSError:
            pass
        print("تم التفويض وحُفظ في token.json — لن تحتاج تكرار هذه الخطوة")

    # 3) لا توكن صالح: الوضع المحلي العادي (نافذة متصفح تلقائية)
    if not creds or not creds.valid:
        if args.check:
            sys.exit("لا يوجد توكن صالح. شغّل: python modules/03_oauth_setup.py"
                     " (محلياً) أو --url ثم --code (على السيرفر)")
        print("ستفتح الآن نافذة موافقة Google في متصفحك الافتراضي...")
        print("  1) سجّل الدخول بحساب يوتيوب الذي تريد النشر منه (حساب القناة الجديدة).")
        print("  2) إن ظهرت رسالة 'لم يُتحقق من التطبيق' اختر: Advanced ثم Go to ... (unsafe)")
        print("     — هذا طبيعي لتطبيقك الخاص وسيقصر على مشروعك أنت فقط.")
        print("  3) فعّل الخيارين: إدارة فيديوهاتك + إدارة حسابك على يوتيوب، ثم Continue.")
        flow = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES)
        creds = flow.run_local_server(port=0, prompt="consent")
        token.write_text(creds.to_json(), encoding="utf-8")
        print("حُفظ التفويض محلياً في token.json — لن تحتاج تكرار هذه الخطوة")

    verify_channel(creds)


if __name__ == "__main__":
    main()
