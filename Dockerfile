# =============================================================================
#  SepsisGuard — صورة Docker للنشر
#  تعمل كما هي على: Render · Hugging Face Spaces · Koyeb · Fly.io · Railway
# =============================================================================
FROM python:3.12-slim

# إعدادات بايثون: سجلات فورية + بلا ملفات .pyc + بلا كاش للمكتبات
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8000

# libgomp1 مطلوبة من xgboost و lightgbm لكي تعمل بلا أخطاء
RUN apt-get update \
 && apt-get install -y --no-install-recommends libgomp1 \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# نُثبّت المكتبات أولاً (طبقة مُخزَّنة — إعادة البناء تصبح أسرع بكثير)
COPY requirements-prod.txt ./
RUN pip install --no-cache-dir -r requirements-prod.txt

# ثم بقية ملفات المشروع
COPY . .

EXPOSE 8000

# نشغّل الخادم على كل الواجهات، والمنفذ من متغيّر البيئة PORT
CMD ["sh", "-c", "uvicorn app:app --host 0.0.0.0 --port ${PORT}"]
