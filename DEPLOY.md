# 🚀 نشر SepsisGuard على الإنترنت (استضافة مجانية)

هذا الدليل يشرح خطوة بخطوة كيف ترفع الموقع على الإنترنت مجانًا.
المشروع **جاهز للنشر**: فيه `Dockerfile` و`requirements-prod.txt` و`.dockerignore`.

---

## ⚙️ 1) ما جُهِّز مسبقًا

| الملف | الوظيفة |
|---|---|
| `Dockerfile` | صورة تشغيل جاهزة (تعمل على Render · HF Spaces · Koyeb · Fly.io) |
| `requirements-prod.txt` | مكتبات التشغيل فقط (بلا jupyterlab/optuna) — صورة أخف بمرتين |
| `.dockerignore` | يستبعد بيانات التدريب والرسوم والتوثيق (توفير مساحة ووقت بناء) |
| `service.py` | **تحميل ذكي للنماذج**: يحمّل النموذج عند أول استخدام فقط (يوفّر ذاكرة كبيرة) |
| `app.py` | يقرأ المنفذ من `PORT` ويستمع على `0.0.0.0` (شرط كل الاستضافات) |
| `web/security.py` | كوكي `Secure` عند HTTPS، والمفتاح السري من `SEPSISGUARD_SECRET` |
| `web/store.py` | إنشاء حساب المدير من متغيّرات البيئة (يمنع استيلاء زائر على `/setup`) |

---

## 🔐 2) متغيّرات البيئة المطلوبة

اضبطها في لوحة الاستضافة (Environment / Secrets):

| المتغيّر | القيمة | لماذا؟ |
|---|---|---|
| `SEPSISGUARD_SECRET` | نص عشوائي طويل (64 حرفًا) | توقيع جلسات المستخدمين — بدونه تُبطل الجلسات عند كل إعادة تشغيل |
| `SEPSISGUARD_HTTPS` | `1` | يجعل الكوكي `Secure` (HTTPS فقط) |
| `SEPSISGUARD_ADMIN_USER` | مثال: `admin` | يُنشئ حساب المدير تلقائيًا عند أول تشغيل |
| `SEPSISGUARD_ADMIN_PASS` | كلمة مرور قوية (8+ أحرف) | كلمة مرور المدير |
| `SEPSISGUARD_ADMIN_NAME` | مثال: `مدير النظام` | (اختياري) الاسم الكامل |

> ⚠️ **مهم:** بدون `SEPSISGUARD_ADMIN_USER/PASS` سيصبح رابط `/setup` مفتوحًا لأي زائر،
> وأول من يفتحه يستطيع تولّي حساب مدير النظام. لذلك **لا تتركهما فارغين عند النشر العام**.

---

## 💻 3) التشغيل محليًا (كالمعتاد)

```powershell
cd B:\Projects\attendance-system\sepsis-guard
.\.venv\Scripts\python.exe app.py
# ثم افتح: http://127.0.0.1:8000
```

---

## 🐳 4) تجربة صورة Docker محليًا (اختياري — يحتاج Docker Desktop)

```powershell
cd B:\Projects\attendance-system\sepsis-guard
docker build -t sepsisguard .
docker run -p 8000:8000 -e SEPSISGUARD_SECRET=dev-secret ^
  -e SEPSISGUARD_ADMIN_USER=admin -e SEPSISGUARD_ADMIN_PASS=admin12345 sepsisguard
```

---

## ☁️ 5) النشر — اختر منصة

### الخيار (أ) Hugging Face Spaces — **الأفضل لمشاريع الذكاء الاصطناعي**
- مجاني تمامًا بلا بطاقة بنكية · **16 GB ذاكرة** (لا خطر OOM) · 2 معالج.
- الخطوات:
  1. أنشئ حسابًا على <https://huggingface.co/join>.
  2. `New Space` ← الاسم `SepsisGuard` ← **SDK: Docker** ← Template: **Blank** ← Public.
  3. من `Settings → Access Tokens` أنشئ توكنًا بصلاحية **Write**.
  4. ارفع الملفات عبر Git:

```bash
cd B:/Projects/attendance-system/sepsis-guard
git init && git add . && git commit -m "SepsisGuard"
git remote add hf https://huggingface.co/spaces/<USERNAME>/SepsisGuard
git push hf main
```
  5. أضف المتغيّرات من `Settings → Variables and secrets`.
  6. سيظهر الموقع على: `https://<USERNAME>-sepsisguard.hf.space`

> ملاحظة: HF Spaces يحتاج ملف `README.md` في الجذر فيه سطر `sdk: docker` — سنضيفه عند التنفيذ.

### الخيار (ب) Render — **الأسهل لأن لديك حسابًا عليه**
- مجاني · لكن **512 MB ذاكرة فقط** ويتنام بعد 15 دقيقة خمول (أول زيارة تستغرق ~50 ثانية).
- الخطوات:
  1. ارفع المشروع إلى GitHub (مستودع جديد أو مجلد داخل مستودعك الحالي).
  2. <https://dashboard.render.com> ← **New +** ← **Blueprint** أو **Web Service**.
  3. اختر المستودع، وحدّد:
     - **Runtime:** Docker
     - **Dockerfile Path:** `sepsis-guard/Dockerfile` (إن كان داخل مستودع أكبر)
        أو `./Dockerfile` (إن كان مستودعًا مستقلاً)
     - **Health Check Path:** `/health`
     - **Plan:** Free
  4. أضف متغيّرات البيئة (القسم 2) ثم Deploy.

> ⚠️ مع 512 MB قد تنفد الذاكرة عند أول تحليل (لأن SHAP + matplotlib ثقيلان).
> الحل: استخدم Hugging Face Spaces، أو ارقِّ الخطة.

### الخيار (ج) Koyeb / Fly.io
نفس الفكرة: اختر Docker، وحدّد مسار `Dockerfile`، وأضف المتغيّرات. كلاهما له طبقة مجانية.

---

## 🧪 6) بعد النشر — تحقّق من هذه النقاط

1. افتح `https://<your-url>/health` → يجب أن يظهر:
   `{"status":"ok","loaded_models":[...],"best_model":"xgboost"}`
2. افتح الموقع ← سجّل الدخول بحساب المدير الذي ضبطته في المتغيّرات.
3. تحقّق من `/login` (تصميم الباندا) و`/register` و`/quick`.
4. أنشئ مريضًا وشغّل تحليلًا للتأكد من عمل SHAP و YouTube/PubMed.

---

## ⚠️ 7) ملاحظات مهمة قبل النشر العام

- **قاعدة SQLite مؤقتة:** على الخطط المجانية تُمسح `data/app.db` عند كل إعادة نشر
  (تُعاد البذور تلقائيًا). إن أردت حفظًا دائمًا: استخدم قرصًا دائمًا (مدفوع) أو
  قاعدة Postgres مجانية على <https://neon.tech>.
- **بيانات المرضى:** كلها **بيانات محاكاة** تعليمية، لا تدخلها في أي مستشفى حقيقي.
- **PubMed:** يحتاج إنترنت صادر من الخادم — متاح في كل المنصات أعلاه.
- **ملاحظة أخلاقية:** أداة دعم قرار تعليمية، لا تُغني عن التقييم الطبي السريري.
