# 🎬 YouTube Auto Channel — Stickman Edition

بوت مجاني بالكامل يصنع فيديوهات **Shorts متحركة بشخصيات ستيك مان** (قصة بمشاهد، صوت، تعليق نصي متزامن، ألوان وأيقونات) ويرفعها إلى يوتيوب تلقائيًا عبر GitHub Actions.

## كيف يعمل

```
موضوع  ──►  Groq (أو Gemini / OpenAI)  ──►  سكريبت مشاهد JSON
                                              │  (فشل الكل؟ ► قصة جاهزة من src/stickman_bank.py)
                                              ▼
              Piper TTS (أو gTTS) لكل مشهد  ──►  مدة كل مشهد = مدة صوته
                                              ▼
              src/stickman_engine.py (Pillow)  ──►  FFmpeg  ──►  MP4 عمودي
                                              ▼
                              رفع إلى يوتيوب + إشعار Discord (اختياري)
```

- الفيديو الواحد: 6–8 مشاهد + مشهد ختامي ≈ 35–50 ثانية.
- لا يحتاج أي خدمة مدفوعة: Groq وPiper وPillow وFFmpeg كلها مجانية.

## التشغيل على GitHub Actions

1. ارفع المشروع إلى مستودع GitHub.
2. **Settings → Secrets and variables → Actions** وأضف:
   `GROQ_API_KEY` ، `YOUTUBE_CLIENT_ID` ، `YOUTUBE_CLIENT_SECRET` ، `YOUTUBE_REFRESH_TOKEN`
   (اختياري: `GEMINI_API_KEY` ، `OPENAI_API_KEY` ، `DISCORD_WEBHOOK_URL`).
3. **Settings → Actions → General → Workflow permissions** اختر **Read and write permissions**
   (ضروري لحفظ `data/used_topics.json` كي لا تتكرر المواضيع).
4. **Actions → Daily Stickman YouTube Upload → Run workflow**.
   اختر `auto_upload = false` في أول مرة: يُولّد الفيديو دون رفع، وتنزّله من **Artifacts** لتراجعه.

الجدولة الافتراضية `0 */6 * * *` (كل 6 ساعات). GitHub قد يؤخر أو يتخطى بعض التشغيلات المجدولة وقت الازدحام.

## التشغيل المحلي

```bash
pip install -r requirements.txt        # وثبّت ffmpeg على جهازك
cp .env.example .env                   # عدّل المفاتيح

python main.py --demo                  # فيديو تجريبي بلا إنترنت ولا رفع (صوت صامت إن لم يوجد Piper)
python main.py --no-upload             # يولّد فيديو حقيقيًا بالذكاء الاصطناعي دون رفع
python main.py --topic "Why do we yawn?" --format myth --no-upload
python main.py --once                  # توليد + رفع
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

## الاختبارات (بلا إنترنت)

```bash
python tests/test_engine.py /tmp       # يرسم كل الوضعيات والأيقونات (صور للمراجعة)
python tests/test_script.py            # التحقق من السكريبت والبنك والصوت
```

## ملاحظات مهمة

- **مراجعة المحتوى:** الذكاء الاصطناعي قد يخطئ في المعلومات. راجع عينات من الفيديوهات دوريًا، خصوصًا بعد تغيير الـ prompt.
- **سياسات يوتيوب:** نشر عدد كبير من الفيديوهات بقالب متشابه قد يُصنَّف "محتوى مكرر/منتج بكثرة" ويؤثر على الأرباح. نوّع المواضيع والصيغ وراقب الأداء.
- **مشاريع Google غير المدقَّقة** قد تُقيَّد فيها الفيديوهات المرفوعة عبر الـ API إلى "خاص" حتى تتم مراجعة المشروع.
- ملفا `data/used_topics.json` و`data/uploaded_videos.json` يُحفظان تلقائيًا في المستودع بعد كل تشغيل.
