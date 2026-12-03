# 🎬 YouTube Auto Channel — Stickman Edition

بوت مجاني بالكامل يصنع فيديوهات **Shorts متحركة بشخصيات ستيك مان** (قصة بمشاهد، صوت، تعليق نصي متزامن، ألوان وأيقونات) ويرفعها إلى يوتيوب تلقائيًا عبر GitHub Actions.

## الأنماط

| `VIDEO_STYLE` | الناتج |
|---|---|
| `stickman_long` | فيديو **أفقي 16:9 طويل (~15 دقيقة)** مرة يوميًا من `daily.yml` |
| `stickman` | Shorts عمودي 9:16 (~45 ثانية) — مرتان يوميًا من `daily.yml` |
| `terminal` | الأسلوب القديم |

## كيف يعمل الفيديو الطويل (كله بأدوات مجانية)

```
موضوع ─► مخطط (Groq ► Gemini ► OpenAI) ─► كل قسم يُكتب بطلب مستقل (10–16 مشهدًا)
                                          │   مع ملخص آخر مشهد لتفادي التكرار
          ┌───────────────────────────────┤
          ▼                               ▼
  صور Cloudflare (FLUX)            صوت: Gemini TTS لكل مشهد
  خلفية لكل قسم + لقطات            (فشل/نفاد حصة؟ ► كل الفيديو بـ Piper: صوت واحد)
          └───────────────┬───────────────┘
                          ▼
   محرك ستيك مان الأفقي (Pillow) ─ تصيير متوازٍ على كل الأنوية ─► FFmpeg
                          ▼
   MP4 + فصول (Chapters) في الوصف + صورة مصغرة ─► رفع إلى يوتيوب
```

- **الصور:** حصة Cloudflare المجانية `10,000 Neurons` يوميًا مشتركة، وليست عدد صور ثابتًا. لذلك `MAX_IMAGES=30` (خلفية لكل قسم + لقطات كاملة الشاشة). عند نفاد الحصة أو فشل الصور يكمل الفيديو بالخلفيات المرسومة بالكود دون توقف.
- **الصوت:** Gemini TTS مجاني بحدود تراها في `aistudio.google.com/rate-limit`. الفيديو الطويل ~140 طلبًا، لذا `GEMINI_TTS_PAUSE=6` ثوانٍ بين الطلبات. لو تجاوزت حصتك اليومية ينتقل تلقائيًا إلى Piper.
- **السكريبت الطويل:** كتابة على مراحل مع قواعد دقة صارمة، لكن الذكاء الاصطناعي قد يخطئ. **راجع الفيديو قبل تفعيل الرفع التلقائي** (شغّل `daily.yml` يدويًا مع `auto_upload=false`).
- **إن فشل السكريبت** (كل المزودين) لا يُنشر فيديو بديل رديء؛ يتوقف التشغيل ويظهر الخطأ في السجل.

## الموارد على GitHub Actions

| | التقدير |
|---|---|
| تصيير 15 دقيقة (1280×720، 15 إطارًا/ث) | ~0.14 ث/إطار لكل نواة ⇒ ~32 دقيقة نواة واحدة، ~16 دقيقة على نواتين |
| توليد صوت Gemini (140 طلبًا) | ~20 دقيقة (مع الفاصل 6 ث) أو دقائق قليلة مع Piper |
| المجموع | قد يصل ~45–60 دقيقة يوميًا |

المستودع **الخاص** له حصة دقائق شهرية محدودة (راجع Settings ← Billing)، وقد تقترب منها بهذا الاستهلاك. الخيارات: مستودع عام (بلا حد للدقائق؛ الأسرار تبقى مخفية لكن الكود وملفات `data/` تصبح ظاهرة)، أو `TTS_PROVIDER=piper` لتوفير دقائق الصوت، أو `LONG_TARGET_MINUTES` أقل.

## التشغيل على GitHub Actions

1. أسرار المستودع (Settings ← Secrets and variables ← Actions): `GROQ_API_KEY` ، `GEMINI_API_KEY` (أو `GIMINI_API`) ، `CLOUDFLARE_ACCOUNT_ID` ، `CLOUDFLARE_API_TOKEN` ، `YOUTUBE_CLIENT_ID` ، `YOUTUBE_CLIENT_SECRET` ، `YOUTUBE_REFRESH_TOKEN` (اختياري: `OPENAI_API_KEY` أو `OPEN_IA_S` ، `DISCORD_WEBHOOK_URL`).
2. Settings ← Actions ← General ← Workflow permissions: **Read and write permissions** (لحفظ `data/`).
3. Actions ← **Daily Long Stickman Video** ← Run workflow: اجعل `auto_upload=false` و`minutes=3` أول مرة لتجربة سريعة، ونزّل الفيديو من **Artifacts**.
4. إن أعجبك، شغّله بـ 15 دقيقة، ثم فعّل الرفع التلقائي. الجدولة (UTC): Short صباحًا `17 7`، فيديو طويل `43 12`، Short ليلًا `29 20`. عدّل أسطر `cron` في `daily.yml` لتغيير الأوقات.

## التشغيل المحلي

```bash
pip install -r requirements.txt        # وثبّت ffmpeg على جهازك
cp .env.example .env                   # عدّل المفاتيح

python main.py --demo                  # Short تجريبي بلا إنترنت ولا رفع (صوت صامت إن لم يوجد Piper)
python main.py --demo-long             # فيديو طويل تجريبي (~4 دقائق) من القصص الجاهزة، بلا إنترنت
python main.py --no-upload             # يولّد فيديو حقيقيًا بالذكاء الاصطناعي دون رفع
python main.py --topic "Why do we yawn?" --format myth --no-upload
python main.py --once                  # توليد + رفع
python main.py --style stickman_long --no-upload   # فيديو طويل حقيقي دون رفع
python main.py --style terminal        # الأسلوب القديم (Terminal)
python main.py --config / --test / --stats / --list-topics
```

الصيغ: `explainer` (سؤال فضول) · `myth` (خرافة مقابل حقيقة) · `story` (حوار بشخصيتين).

## تخصيص الشكل

كل مشهد يُوصف ببيانات بسيطة (انظر `src/stickman_engine.py` أعلى الملف). الذكاء الاصطناعي يختار المكان والأغراض لكل مشهد حسب الكلام.

| الحقل | القيم |
|---|---|
| `theme` (المكان) | room, outdoor, city, lab, classroom, sunset, ocean, space, evening + خلفيات سادة: light, warm, mint, sky, night |
| `props` (حتى 2) | tree, tv, table, bed, door, flask, trophy, chair, lamp, book |
| `board` | نص السبورة (سطران `\|`) — يعمل مع `classroom` فقط |
| `chars[].pose` | idle, talk, shrug, think, point, wave, laugh, shock, sad, celebrate, walk, run, tickle, tickle_self, cold, angry, sleep |
| `chars[].accessory` | glasses, hat, crown, cap |
| `icons` | question, exclaim, bulb, heart, clock, money, star, check, cross, zzz, warning, bolt, music, snow |
| `bubble` / `bubble_kind` | نص الفقاعة · `say` أو `think` |
| `camera` | in (تقريب) · out (ابتعاد) · none |

مؤثرات تلقائية: رمش، حواجب تعبّر عن الشعور، عرق عند الصدمة، دموع، علامة غضب، قصاصات احتفال، خطوط سرعة للجري، اهتزاز كاميرا عند الصدمة، وخلفية تتحرك عند المشي والجري، وانتقال انزلاقي بين المشاهد.

- **إضافة قصة جاهزة:** انسخ أي قصة في `src/stickman_bank.py`.
- **وضعية أو مكان أو غرض جديد:** أضف دالة (`_p_xxx` أو `_bg_xxx` أو `_prop_xxx`) وسجّلها في `POSES` أو `THEMES`+`BACKGROUNDS` أو `PROPS`.
- **موسيقى خلفية:** ضع ملفات mp3/wav في `assets/music/` (تُخلط بمستوى منخفض؛ تأكد من حقوق استعمالها).
- **جودة أعلى:** `STICKMAN_WIDTH=1080` (التصيير أبطأ ~2.5 مرة).
- **زمن التصيير:** فيديو 45 ثانية بدقة 720p يستغرق حوالي 2.5 دقيقة على جهاز بمعالج واحد، وهذا ضمن حد 30 دقيقة في Actions.

## استكشاف الأخطاء

- **`HTTP 404` من Groq أو Gemini:** المزوّد أوقف النموذج. المشروع يكتشف بديلًا تلقائيًا من قائمة المزوّد (`src/models.py`) ويسجّل `switching to '...'`. لتثبيت نموذج بعينه اضبط `GROQ_MODEL` أو `GEMINI_MODEL`.
- **`HTTP 429` من OpenAI:** لا رصيد (`insufficient_quota`). OpenAI اختياري، يمكن تجاهله.
- **تُنشر قصص جاهزة بدل قصص الذكاء الاصطناعي:** معناها أن كل المزودين فشلوا. راجع سطور `Groq:` و`Gemini:` في سجل الخطوة. كل قصة جاهزة تُنشر مرة واحدة فقط، وبعد استنفادها يتوقف النشر بدل التكرار.
- **تشغيلات مجدولة لا تظهر:** GitHub قد يتخطاها. لذلك لكل موعد 3 محاولات، والحارس `scripts/should_run.py` يمنع التكرار.

## الاختبارات (بلا إنترنت)

```bash
python tests/test_engine.py /tmp       # يرسم كل الوضعيات والأيقونات (صور للمراجعة)
python tests/test_script.py            # التحقق من السكريبت والبنك والصوت
python tests/test_long.py              # الفيديو الطويل بردود وهمية (LLM وCloudflare وGemini TTS)
python tests/test_models.py            # اكتشاف النماذج تلقائيًا عند 404
```

## ملاحظات مهمة

- **مراجعة المحتوى:** الذكاء الاصطناعي قد يخطئ في المعلومات. راجع عينات من الفيديوهات دوريًا، خصوصًا بعد تغيير الـ prompt.
- **سياسات يوتيوب:** نشر عدد كبير من الفيديوهات بقالب متشابه قد يُصنَّف "محتوى مكرر/منتج بكثرة" ويؤثر على الأرباح. نوّع المواضيع والصيغ وراقب الأداء.
- **مشاريع Google غير المدقَّقة** قد تُقيَّد فيها الفيديوهات المرفوعة عبر الـ API إلى "خاص" حتى تتم مراجعة المشروع.
- ملفا `data/used_topics.json` و`data/uploaded_videos.json` يُحفظان تلقائيًا في المستودع بعد كل تشغيل.
