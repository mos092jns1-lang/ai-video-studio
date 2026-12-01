#!/usr/bin/env bash
# push_to_github.sh — يرفع هذه الحزمة إلى مستودع GitHub الخاص بك بأمان
# يلتزم .gitignore: لن يرفع client_secret.json ولا token.json ولا المخرجات.
#
# الاستخدام:
#   bash tools/push_to_github.sh
#
# قبل التشغيل أنشئ توكناً شخصياً (Personal Access Token - classic):
#   GitHub → Settings → Developer settings → Personal access tokens →
#   Tokens (classic) → Generate new token → علّم: repo (كامل)
#   التوكن يُطلب مرة واحدة أثناء التشغيل ولا يُخزن في أي ملف.

set -e

REPO_URL="https://github.com/mos092jns1-lang/ai-video-studio.git"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "=============================================================="
echo " رفع حزمة ai-video-studio إلى:"
echo " $REPO_URL"
echo "=============================================================="

if ! command -v git >/dev/null 2>&1; then
  echo "خطأ: git غير مثبت — ثبّته أولاً (https://git-scm.com)"
  exit 1
fi

# تهيئة المستودع المحلي عند أول تشغيل
if [ ! -d .git ]; then
  git init -b main
  echo "تهيئة مستودع محلي جديد (فرع main)"
fi

git add -A
echo
echo "الملفات التي سيُرفعها هذا الالتزام:"
git status --short
echo

# تحقق أمني صريح — يجب ألا يكون أي ملف سر مراحل الرفع أبداً
if git diff --cached --name-only | grep -qE "client_secret\.json|token\.json"; then
  echo "توقف أمني: يوجد ملف سر في قائمة الرفع! افحص .gitignore."
  exit 1
fi

git commit -m "تحديث الحزمة: الجدول المتناوب (شورتس x2 + حلقة طويلة) + ربط OAuth + استراتيجية المحتوى" --allow-empty

# ربط المستودع البعيد عند أول تشغيل
if ! git remote get-url origin >/dev/null 2>&1; then
  git remote add origin "$REPO_URL"
fi

echo "سيُطلب منك الآن: اسم المستخدم + التوكن الشخصي (كلمة المرور)."
echo "لا تنشئ توكناً بصلاحيات أكثر من repo."
git push -u origin main
echo
echo "تم الرفع بنجاح إلى: $REPO_URL"
