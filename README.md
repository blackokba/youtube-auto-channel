# 🎬 YouTube Auto AI Channel — Terminal Shorts Edition (100% Open Source)

قناة YouTube Shorts أوتوماتيكية بالكامل: توليد موضوع → سكريبت + كويز عبر AI
→ صوت طبيعي → فيديو بأسلوب **Terminal** (شاشة سوداء + كتابة متزامنة مع
الصوت + 10 ثواني تفكير + كشف الجواب) → رفع تلقائي على يوتيوب كـ Short.

## ✨ مواصفات الفيديو الجديدة

| الخاصية | القيمة |
|---|---|
| الطول | **60.0 ثانية بالضبط** (مقاس Shorts) |
| المقاس | 1080×1920 عمودي |
| تزامن الكتابة | مضبوط تلقائيًا حسب مدة الصوت الحقيقية |
| وقت التفكير | **10 ثواني ثابتة** (عدّاد تنازلي مرئي) قبل كشف الجواب |
| الألوان | أخضر نيون + سيان + أصفر فاقع على خلفية شبه سوداء (تباين عالي) |
| الصوت | narration + صمت مُضاف تلقائيًا ليطابق 60 ثانية بالضبط |

## 📁 هيكل المشروع

```
youtube-auto-channel/
├── src/
│   ├── config.py                    # كل الإعدادات المركزية
│   ├── logger.py                    # تسجيل موحّد للوقات
│   ├── groq_integration.py          # توليد السكريبت عبر Groq (Llama 3.3 70B)
│   ├── topic_finder.py              # اختيار المواضيع بلا تكرار
│   ├── tts_engine.py                # Piper TTS + fallback gTTS
│   ├── terminal_shorts_generator.py # محرك بناء الفيديو (Terminal Style)
│   ├── generator.py                 # يربط Groq + TTS + الفيديو
│   ├── uploader.py                  # رفع اليوتيوب عبر OAuth
│   ├── scheduler.py                 # جدولة محلية (--schedule)
│   └── notifications.py             # إشعارات Discord
├── .github/workflows/daily.yml      # تشغيل تلقائي كل 6 ساعات
├── main.py
├── requirements.txt
├── topics.txt
└── .env.example
```

## 🔑 Secrets GitHub المطلوبة

| Secret | من وين |
|---|---|
| `GROQ_API_KEY` | [console.groq.com](https://console.groq.com) — مجاني |
| `YOUTUBE_CLIENT_ID` | Google Cloud Console |
| `YOUTUBE_CLIENT_SECRET` | Google Cloud Console |
| `YOUTUBE_REFRESH_TOKEN` | OAuth flow (راجع الشرح تحت) |
| `DISCORD_WEBHOOK_URL` | Discord (اختياري) |

### توليد YOUTUBE_REFRESH_TOKEN
1. تأكد أن OAuth App فـ Google Cloud Console فوضع **"In production"** (ماشي Testing).
2. استعمل `google-auth-oauthlib` محليًا أو فـ Colab للحصول على `authorization_url`.
3. سجل الدخول، وافق، خذ الـ `code` من الرابط الراجع.
4. بدّله بـ refresh_token عبر `flow.fetch_token(code=code)`.
5. خزّنه فـ GitHub Secrets.

⚠️ لو ماستعملتيش التطبيق لمدة 6 أشهر، أو غيّرتي كلمة السر، أو رجعتي لوضع
"Testing" (كيلغي التوكن بعد 7 أيام)، خاصك تعاود تولد توكن جديد.

## 🚀 الاستخدام

```bash
# Local — فيديو واحد
python main.py --once

# فرض موضوع/لغة/صيغة معينة
python main.py --topic "space mysteries" --lang en --format quiz

# اختبار كل الاتصالات (Groq, TTS, YouTube, Discord)
python main.py --test

# إحصائيات القناة
python main.py --stats

# وضع جدولة محلي (بديل عن GitHub Actions)
python main.py --schedule
```

## 📦 Stack تقني

| المكوّن | التقنية | التكلفة |
|---|---|---|
| السكريبت + الكويز | Groq (Llama 3.3 70B) | **مجاني** |
| الصوت | Piper TTS (+ gTTS fallback) | **مجاني** |
| الفيديو | Pillow + FFmpeg (Terminal style) | **مجاني** |
| الرفع | YouTube Data API v3 | كوتا مجانية |
| الجدولة | GitHub Actions (كل 6 ساعات) | **مجاني** |
