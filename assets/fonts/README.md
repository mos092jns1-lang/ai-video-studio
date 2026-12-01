# خطوط الهوية — Tajawal

خط القناة الرسمي هو **Tajawal** (رخصة SIL OFL الحرة — الاستخدام التجاري مسموح)،
وهو المستخدم في كل التسميات التوضيحية والمصغرات (BRANDING.md).

- يُنزَّل تلقائياً عند أول تشغيل لوحدة الإنتاج المحلي:
  `python modules/08_produce_short.py --ep s01`
- أو يدوياً على أي جهاز تشغيل:

```bash
mkdir -p assets/fonts
curl -L -o assets/fonts/Tajawal-ExtraBold.ttf https://raw.githubusercontent.com/google/fonts/main/ofl/tajawal/Tajawal-ExtraBold.ttf
curl -L -o assets/fonts/Tajawal-Bold.ttf      https://raw.githubusercontent.com/google/fonts/main/ofl/tajawal/Tajawal-Bold.ttf
curl -L -o assets/fonts/Tajawal-Regular.ttf    https://raw.githubusercontent.com/google/fonts/main/ofl/tajawal/Tajawal-Regular.ttf
```

ملفات الخط (ttf) مستثناة من الرفع للمستودع (راجع .gitignore) — نزّلها على كل جهاز تشغيل.
