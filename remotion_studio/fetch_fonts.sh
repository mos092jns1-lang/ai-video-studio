#!/bin/bash
# جلب الخط العربي Cairo من Google Fonts (مجاني) — يُشغّل مرة واحدة فقط
set -e
DIR="$(cd "$(dirname "$0")" && pwd)/public/fonts"
mkdir -p "$DIR"
if [ -f "$DIR/Cairo.ttf" ]; then echo "الخط موجود بالفعل"; exit 0; fi
echo "تنزيل Cairo..."
curl -sL --fail -o "$DIR/Cairo.ttf" \
  "https://github.com/google/fonts/raw/main/ofl/cairo/Cairo%5Bslnt%2Cwght%5D.ttf" \
  || echo "فشل التنزيل — ستُستخدم بدائل الخطوط المتوفرة (DejaVu Sans)"
ls -la "$DIR" || true
