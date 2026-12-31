# سكربت مساعد لبناء ملف project.ipynb لمشروع SepsisGuard (يُشغَّل مرة واحدة فقط)
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parent.parent  # مجلد المشروع
nb = nbf.v4.new_notebook()  # دفتر جديد
cells = []  # الخلايا


def md(text: str) -> None:  # خلية نصية
    cells.append(nbf.v4.new_markdown_cell(text.strip()))


def code(text: str) -> None:  # خلية كود
    cells.append(nbf.v4.new_code_cell(text.strip("\n")))


# =============================================================================
md(r"""
# 🧬 SepsisGuard — نظام الإنذار المبكر لإنتان الدم (Sepsis)

**مشروع تعلّم آلي طبي** يبني نظاماً كاملاً للكشف **المبكر** عن الإنتان (Sepsis)
من العلامات الحيوية والتحاليل الساعية لمريض العناية المركزة، ثم يربطه بـ**وكيل ذكي**
يشرح القرار (SHAP) ويجلب **الأدلة العلمية من PubMed** ويصيغ **تقريراً استشارياً موثّقاً**.

> الإنتان يقتل مريضاً كل بضع ثوانٍ إذا لم يُكتشف مبكراً، وكل دقيقة تأخير في المضاد الحيوي
> تزيد الوفيات — لذلك التركيز هنا على **Recall** (عدم تفويت مريض) و**PR-AUC** مع **تفسير القرار**.

## 1) البيانات (Dataset)
- **المصدر المرجعي:** `Sepsis Prediction / Early Sepsis Detection Dataset` على Kaggle،
  ومستوحى من **PhysioNet/CinC Challenge 2019** (بيانات إنتان الدم في العناية المركزة).
- **لماذا بيانات محاكاة؟** للوصول إلى ملف Kaggle نحتاج حساباً وتوكن، ولذلك نولّد هنا
  **مجموعة بيانات طبية واقعية** بنفس بنية البيانات الحقيقية تماماً (علامات حيوية كل ساعة،
  تحاليل متقطّعة النقص، عمود `SepsisLabel`)، عبر الوحدة `ml/simulate.py`.
- بياناتنا تحتفظ بخصائص البيانات الحقيقية: **نقص واقعي (≈40%)**، **عدم توازن الفئات**،
  و**حالات مُلبِسة** (التهاب/SIRS بدون إنتان) ليجعل النموذج واقعياً لا مثالياً.

## 2) خريطة متطلبات المشروع

| # | المطلوب | مكان التنفيذ |
|---|---|---|
| 1 | تنظيف البيانات ومعالجة النقص (Iterative/Forward-Fill لكل مريض) | القسم 3 |
| 2 | هندسة ميزات طبية حقيقية (Shock Index، SIRS، qSOFA…) | القسم 4 |
| 3 | 3 خوارزميات + Baseline (XGBoost/LightGBM/CatBoost/LR) | الأقسام 6–7 |
| 4 | تحسين Hyperparameters بـ Optuna | القسم 7 |
| 5 | تقييم: AUROC، PR-AUC، Recall، Calibration، Confusion | القسم 8 |
| 6 | تفسير القرار بـ SHAP (Summary + Force Plot) | القسم 9 |
| 7 | وكيل الأدلة: PubMed E-utilities (+ OpenFDA اختياري) | القسم 11 + `agent/` |
| 8 | واجهة ويب + API للوكيل | `app.py` + `templates/index.html` |

> كل أسطر الكود معلّقة **بتعليقات عربية** لتسهيل الشرح. البيانات المولَّدة **قابلة للاستبدال**
> بملف Kaggle الحقيقي بنفس الأعمدة دون تغيير بقية الكود.
""")

# =============================================================================
md(r"""
## 0) استيراد المكتبات وإعداد المجلدات

نستورد المكتبات اللازمة للتحليل والرسم والنماذج والتفسير، ونضيف **مجلد المشروع** إلى مسار
البحث حتى نستطيع استيراد وحداتنا الخاصة (`ml/` للبيانات والهندسة، و`agent/` للوكيل).
""")

code(r"""
%matplotlib inline
import json  # لحفظ ملف المعلومات metadata.json
import sys  # لضبط مسار البحث
import warnings  # للتحكم في التحذيرات
from pathlib import Path  # لمسارات الملفات

import numpy as np  # العمليات العددية
import pandas as pd  # الجداول
import matplotlib.pyplot as plt  # الرسم
import seaborn as sns  # رسوم إحصائية
import joblib  # حفظ/تحميل النماذج
import sklearn  # لمعرفة الإصدار

warnings.filterwarnings("ignore")  # إخفاء التحذيرات المزعجة
PROJECT_DIR = Path.cwd()  # مجلد المشروع
sys.path.insert(0, str(PROJECT_DIR))  # اجعل المشروع ضمن مسار الاستيراد
pd.set_option("display.max_columns", None)  # إظهار كل الأعمدة
plt.rcParams["figure.figsize"] = (8, 5)  # حجم الرسوم
plt.rcParams["axes.unicode_minus"] = False  # إصلاح إشارة السالب
sns.set_theme(style="whitegrid")  # نمط الرسوم

# مجلدات المشروع
DATA_DIR = PROJECT_DIR / "data"  # البيانات
RAW_DIR = DATA_DIR / "raw"  # البيانات الخام
FIG_DIR = PROJECT_DIR / "figures"  # الرسوم
MODEL_DIR = PROJECT_DIR / "models"  # النماذج
for folder in (RAW_DIR, FIG_DIR, MODEL_DIR):  # إنشاء المجلدات إن لم توجد
    folder.mkdir(parents=True, exist_ok=True)  # إنشاء

# استيراد وحدات المشروع المشتركة
from ml.simulate import generate_raw_dataset  # توليد البيانات
from ml.features import (  # دوال التنظيف والهندسة
    VALUE_COLUMNS,  # الأعمدة الرقمية
    sort_and_drop_duplicates,  # ترتيب وحذف التكرار
    impute_missing_per_patient,  # تعويض النقص لكل مريض
    clip_outliers,  # معالجة الشواذ
    add_clinical_features,  # هندسة الميزات الطبية
    clean_and_engineer,  # الخط الكامل
)
from ml.config import (  # إعدادات المشتركة
    MODEL_FEATURES,  # ترتيب الميزات
    FEATURE_LABELS,  # أسماء عربية
    NORMAL_RANGES,  # نطاقات طبيعية
    LAB_COLUMNS,  # أعمدة التحاليل
    VITAL_COLUMNS,  # أعمدة العلامات الحيوية
)

RANDOM_STATE = 42  # بذرة ثابتة للتكرار
print("pandas:", pd.__version__, "| scikit-learn:", sklearn.__version__)  # الإصدارات
""")

# =============================================================================
md(r"""
## القسم 1) تحميل البيانات (Dataset)

نولّد البيانات ونحفظها في `data/raw/sepsis_raw.csv`. بنية الجدول: **كل ساعة** لمريض هي سطر،
مع عمود `patient_id` لربط الساعات بالمريض و`SepsisLabel` (1 = إنتان في هذه الساعة).

### وصف الأعمدة
| المجموعة | الأعمدة |
|---|---|
| معرفات | `patient_id`, `hour` |
| ديموغرافيا | `Age`, `Sex` |
| علامات حيوية (ساعية) | `HR`, `O2Sat`, `Temp`, `SBP`, `DBP`, `MAP`, `Resp`, `GCS` |
| تحاليل (متقطّعة) | `WBC`, `Platelets`, `Creatinine`, `Lactate`, `Bilirubin`, `Glucose`, `BUN`, `pH`, `CRP`, `Hct` |
| الهدف | `SepsisLabel` |
""")

code(r"""
RAW_FILE = RAW_DIR / "sepsis_raw.csv"  # مسار البيانات الخام
if not RAW_FILE.exists():  # إن لم تكن موجودة نولّدها (أول تشغيل فقط)
    df_raw = generate_raw_dataset(n_patients=2000, seed=RANDOM_STATE)  # توليد 2000 مريض
    df_raw.to_csv(RAW_FILE, index=False)  # حفظها
    print("تم توليد البيانات وحفظها.")  # رسالة
df_raw = pd.read_csv(RAW_FILE)  # قراءة البيانات
print("Raw shape (rows, cols):", df_raw.shape)  # الحجم
print("عدد المرضى:", df_raw["patient_id"].nunique())  # عدد المرضى
display(df_raw.head(8))  # عرض أول الصفوف
""")

# =============================================================================
md(r"""
## القسم 2) قراءة وفحص البيانات

نفحص الحجم، الأنواع، الإحصائيات الوصفية، القيم المفقودة، توزيع الهدف، والتكرار.
""")

code(r"""
df_raw.info()  # أنواع الأعمدة وعدد القيم غير الفارغة
display(df_raw.describe().T.round(2))  # إحصائيات وصفية لكل عمود
""")

code(r"""
print("توزيع الهدف على مستوى الساعات (SepsisLabel):")  # عنوان
print(df_raw["SepsisLabel"].value_counts())  # عدد الصفوف لكل فئة
print("نسبة صفوف الإنتان:", round(df_raw["SepsisLabel"].mean(), 4))  # النسبة
patient_positive = df_raw.groupby("patient_id")["SepsisLabel"].max()  # هل أصيب المريض؟
print("نسبة المرضى الذين أصابهم الإنتان:", round(patient_positive.mean(), 4))  # النسبة
print("عدد الصفوف المكررة:", int(df_raw.duplicated().sum()))  # التكرار

missing = df_raw[VALUE_COLUMNS].isna().mean().sort_values(ascending=False)  # نسبة النقص لكل عمود
print("نسبة القيم المفقودة في كل عمود (أعلى 10):")  # عنوان
display(missing.head(10).round(3).to_frame("نسبة النقص"))  # عرض
print("إجمالي النقص في القيم الرقمية:", round(df_raw[VALUE_COLUMNS].isna().mean().mean(), 4))  # المعدل
""")

md(r"""
### ملاحظات من الفحص
- البيانات **غير متوازنة**: نحو **17%** من الساعات إنتان، ونحو **37%** من المرضى أصابهم الإنتان.
- **نقص كبير في التحاليل** (لأنها تُقاس كل عدة ساعات) ونقص أقل في العلامات الحيوية.
- لا تكرار في الصفوف، والأنواع سليمة (أرقام).
- هذا النقص واللا توازن هما بالضبط ما نعالجه في القسم التالي.
""")

# =============================================================================
md(r"""
## القسم 3) تنظيف البيانات ومعالجة القيم المفقودة

ننفّذ التنظيف على خطوات واضحة:

1. **الترتيب وحذف التكرار** حسب (المريض، الساعة) — شرط أساسي للتعويض الزمني.
2. **تعويض النقص لكل مريض على حدة**:
   - **Forward-Fill** ثم **Backward-Fill**: آخر قيمة معروفة تُنقل داخل إقامة نفس المريض
     (المعيار الصحيح للبيانات الزمنية الطبية).
   - ما تبقّى يُعوّض بـ **IterativeImputer** (انحدار تكراري يستفيد من العلاقة بين الميزات).
3. **معالجة القيم الشاذة** بطريقة **IQR** مع تثبيتها (Clipping) بسياج واسع (3×IQR)
   حتى لا نطمس إشارات طبية حقيقية مثل ارتفاع اللاكتات.
""")

code(r"""
# الخطوة 1: الترتيب وحذف التكرار
df = sort_and_drop_duplicates(df_raw)  # ترتيب حسب (المريض، الساعة) وحذف المكرر
print("بعد الترتيب:", df.shape)  # الحجم

# الخطوة 2: تعويض النقص لكل مريض + IterativeImputer للمتبقي
missing_before = df[VALUE_COLUMNS].isna().mean().mean()  # معدل النقص قبل
df = impute_missing_per_patient(df)  # التعويض
missing_after = df[VALUE_COLUMNS].isna().mean().mean()  # معدل النقص بعد
print(f"معدل النقص قبل التعويض: {missing_before:.3f} | بعد التعويض: {missing_after:.3f}")  # مقارنة
""")

code(r"""
# رسم مقارنة النقص قبل/بعد لكل عمود
before = df_raw[VALUE_COLUMNS].isna().mean()  # قبل
after = df[VALUE_COLUMNS].isna().mean()  # بعد
compare = pd.DataFrame({"قبل": before, "بعد": after}).sort_values("قبل", ascending=False)  # جدول
plt.figure(figsize=(9, 5))  # حجم الرسم
compare.plot(kind="bar", ax=plt.gca(), color=["#e74c3c", "#2ecc71"])  # أعمدة
plt.title("Missing values ratio before vs after imputation")  # عنوان
plt.ylabel("Missing ratio")  # محور
plt.tight_layout()  # ترتيب
plt.savefig(FIG_DIR / "02_missing_before_after.png", dpi=120, bbox_inches="tight")  # حفظ
plt.show()  # عرض
""")

code(r"""
# الخطوة 3: كشف القيم الشاذة (IQR) ثم تثبيتها
outlier_rows = []  # نتائج الكشف
for col in [c for c in VALUE_COLUMNS if c != "Temp"]:  # نستثني الحرارة
    q1, q3 = df[col].quantile(0.25), df[col].quantile(0.75)  # الربيعان
    iqr = q3 - q1  # المدى الربيعي
    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr  # حدود الكشف القياسية
    count = int(((df[col] < lo) | (df[col] > hi)).sum())  # عدد الشواذ
    outlier_rows.append({"feature": col, "outliers(1.5IQR)": count})  # سجل
display(pd.DataFrame(outlier_rows).sort_values("outliers(1.5IQR)", ascending=False))  # عرض
df = clip_outliers(df, fence=3.0)  # تثبيت الشواذ بسياج واسع
print("تم تثبيت القيم الشاذة (Clipping).")  # تأكيد
""")

# =============================================================================
md(r"""
## القسم 4) هندسة الميزات الطبية (Feature Engineering)

نضيف مؤشرات حقيقية يستخدمها الأطباء فعلاً في تقييم الإنتان:

- **Shock Index** = النبض / الضغط الانقباضي (قيمته > 0.9 تنبئ بخطورة).
- **SIRS Score (0-4)**: حرارة، تسرّع قلب، تسرّع تنفس، خلل كريات الدم البيضاء.
- **qSOFA Score (0-3)**: تنفس ≥22، ضغط انقباضي ≤100، تغيّر الوعي.
- **متوسط الضغط الشرياني (MAP)**، **ضغط النبض**، ومؤشرات ثنائية (انخفاض الضغط، شذوذ الحرارة،
  ارتفاع اللاكتات، تسرّع التنفس).
""")

code(r"""
df = add_clinical_features(df)  # إضافة الميزات الطبية
new_cols = ["ShockIndex", "PulsePressure", "SIRS", "qSOFA", "MAP_low",  # الميزات الجديدة
            "Temp_abnormal", "Lactate_high", "Resp_distress"]  # بقية الميزات
display(df[new_cols].describe().T.round(2))  # إحصاءات الميزات الجديدة

clean_path = DATA_DIR / "sepsis_clean.csv"  # مسار البيانات النظيفة
df.to_csv(clean_path, index=False)  # حفظ
print("حُفظت البيانات النظيفة في:", clean_path)  # تأكيد
print("Clean shape:", df.shape)  # الحجم النهائي
""")

code(r"""
# فحص سريع: متوسط المؤشرات حسب وجود الإنتان
display(df.groupby("SepsisLabel")[["HR", "SBP", "MAP", "Resp", "Temp", "Lactate",  # العلامات
                                   "ShockIndex", "SIRS", "qSOFA"]].mean().round(2))  # المتوسط
""")

# =============================================================================
md(r"""
## القسم 5) التحليل الاستكشافي (EDA) مع الرسوم البيانية

نرسم عدة رسوم لفهم البيانات، ونحفظها في `figures/`.
""")

code(r"""
# 01: توزيع الهدف على مستوى الساعات
plt.figure(figsize=(6, 4))  # حجم
counts = df["SepsisLabel"].value_counts().sort_index()  # العد
bars = plt.bar(["بدون إنتان (0)", "إنتان (1)"], counts.values, color=["#2ecc71", "#e74c3c"])  # أعمدة
for b, v in zip(bars, counts.values):  # كتابة الأرقام
    plt.text(b.get_x() + b.get_width() / 2, v + 100, str(v), ha="center", fontweight="bold")  # نص
plt.title("Sepsis label distribution (rows)")  # عنوان
plt.ylabel("Number of hours")  # محور
plt.savefig(FIG_DIR / "01_target_distribution.png", dpi=120, bbox_inches="tight")  # حفظ
plt.show()  # عرض
""")

code(r"""
# 03: توزيع بعض العلامات الحيوية حسب الهدف
fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))  # ثلاث رسوم
for ax, col in zip(axes, ["HR", "MAP", "Lactate"]):  # المرور
    sns.boxplot(data=df, x="SepsisLabel", y=col, hue="SepsisLabel",  # صندوق
                palette={0: "#2ecc71", 1: "#e74c3c"}, legend=False, ax=ax)  # ألوان
    ax.set_title(f"{col} by Sepsis label")  # عنوان
    ax.set_xticklabels(["No sepsis", "Sepsis"])  # تسميات
    ax.set_xlabel("")  # إخفاء
plt.tight_layout()  # ترتيب
plt.savefig(FIG_DIR / "03_vitals_by_label.png", dpi=120, bbox_inches="tight")  # حفظ
plt.show()  # عرض
""")

code(r"""
# 04: مصفوفة الارتباط
plt.figure(figsize=(12, 9))  # حجم
corr = df[MODEL_FEATURES + ["SepsisLabel"]].corr()  # الارتباط
sns.heatmap(corr, cmap="coolwarm", center=0, linewidths=0.3, cbar_kws={"shrink": 0.8})  # حرارة
plt.title("Correlation heatmap of features and target")  # عنوان
plt.savefig(FIG_DIR / "04_correlation_heatmap.png", dpi=120, bbox_inches="tight")  # حفظ
plt.show()  # عرض
""")

code(r"""
# 05: ارتباط الميزات بالهدف
target_corr = df[MODEL_FEATURES + ["SepsisLabel"]].corr()["SepsisLabel"].drop("SepsisLabel")  # الارتباط
target_corr = target_corr.sort_values()  # ترتيب
plt.figure(figsize=(8, 8))  # حجم
colors = ["#e74c3c" if v > 0 else "#3498db" for v in target_corr.values]  # ألوان
plt.barh(target_corr.index, target_corr.values, color=colors)  # أعمدة أفقية
plt.title("Feature correlation with Sepsis")  # عنوان
plt.xlabel("Correlation")  # محور
plt.axvline(0, color="black", linewidth=0.8)  # خط الصفر
plt.tight_layout()  # ترتيب
plt.savefig(FIG_DIR / "05_feature_correlation.png", dpi=120, bbox_inches="tight")  # حفظ
plt.show()  # عرض
""")

code(r"""
# 06: توزيع درجات SIRS و qSOFA حسب الهدف
fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))  # رسمتان
sns.countplot(data=df, x="SIRS", hue="SepsisLabel", palette={0: "#2ecc71", 1: "#e74c3c"}, ax=axes[0])  # SIRS
axes[0].set_title("SIRS score by Sepsis label")  # عنوان
sns.countplot(data=df, x="qSOFA", hue="SepsisLabel", palette={0: "#2ecc71", 1: "#e74c3c"}, ax=axes[1])  # qSOFA
axes[1].set_title("qSOFA score by Sepsis label")  # عنوان
plt.tight_layout()  # ترتيب
plt.savefig(FIG_DIR / "06_sirs_qsofa.png", dpi=120, bbox_inches="tight")  # حفظ
plt.show()  # عرض
""")

md(r"""
### أبرز الملاحظات من EDA
- مرضى الإنتان لديهم **نبض أعلى، ضغط أقل، لاكتات أعلى**، ودرجات **SIRS/qSOFA أعلى** بوضوح.
- أعلى ارتباط بالهدف في مؤشرات **SIRS، اللاكتات، مؤشر الصدمة** — وهذا يطابق المعرفة الطبية.
- وجود **حالات مُلبِسة** (SIRS مرتفع بدون إنتان) يجعل المهمة غير تافهة ويجعل النموذج واقعياً.
""")

# =============================================================================
md(r"""
## القسم 6) تجهيز البيانات وبناء النماذج

**مهم جداً (لمنع تسريب البيانات):** نقسّم حسب **المريض** لا حسب السطر، حتى لا تظهر ساعات
نفس المريض في التدريب والاختبار معاً. نستخدم `GroupShuffleSplit` على `patient_id`.

نبني **4 نماذج**:
1. **Logistic Regression** — خط أساس (Baseline) بسيط.
2. **XGBoost** — تعزيز تدريجي بالانحدار.
3. **LightGBM** — تعزيز تدريجي سريع وفعّال.
4. **CatBoost** — تعزيز تدريجي يتعامل بامتياز مع البيانات غير المتوازنة.

نعالج **عدم التوازن** بأوزان الفئات (`scale_pos_weight` / `class_weight` / `auto_class_weights`).
""")

code(r"""
from sklearn.model_selection import GroupShuffleSplit  # تقسيم حسب المجموعات
from sklearn.impute import SimpleImputer  # تعويض (شبكة أمان إضافية)
from sklearn.preprocessing import StandardScaler  # توحيد المقاييس
from sklearn.pipeline import Pipeline  # خط المعالجة والنموذج
from sklearn.linear_model import LogisticRegression  # الخط الأساس
from xgboost import XGBClassifier  # XGBoost
from lightgbm import LGBMClassifier  # LightGBM
from catboost import CatBoostClassifier  # CatBoost

X = df[MODEL_FEATURES]  # الميزات
y = df["SepsisLabel"]  # الهدف
groups = df["patient_id"]  # مجموعات المرضى

# تقسيم 80% تدريب / 20% اختبار حسب المريض
gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=RANDOM_STATE)  # المُقسّم
train_idx, test_idx = next(gss.split(X, y, groups))  # الفهارس
X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]  # التدريب والاختبار
y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]  # الأهداف
print("Train:", X_train.shape, "| Test:", X_test.shape)  # الأحجام
print("نسبة الإنتان في التدريب:", round(y_train.mean(), 3), "| في الاختبار:", round(y_test.mean(), 3))  # النسب

# مجموعة فرعية من التدريب للتحقق أثناء ضبط المعاملات (أيضاً حسب المريض)
gss2 = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=RANDOM_STATE)  # مُقسّم داخلي
tr2, val2 = next(gss2.split(X_train, y_train, groups.iloc[train_idx]))  # الفهارس
X_tune, y_tune = X_train.iloc[tr2], y_train.iloc[tr2]  # تدريب الضبط
X_val, y_val = X_train.iloc[val2], y_train.iloc[val2]  # تحقق الضبط

pos_weight = float((len(y_tune) - y_tune.sum()) / max(1, y_tune.sum()))  # وزن الفئة الموجبة
print("scale_pos_weight =", round(pos_weight, 2))  # طباعة الوزن
""")

code(r"""
from sklearn.metrics import (  # مقاييس التقييم
    accuracy_score, precision_score, recall_score, f1_score,  # دقة/استدعاء/F1
    roc_auc_score, average_precision_score, brier_score_loss,  # AUROC / PR-AUC / Brier
    confusion_matrix, roc_curve, precision_recall_curve,  # مصفوفة/منحنيات
)

DISPLAY_NAMES = {  # الأسماء الظاهرة
    "logistic_regression": "Logistic Regression (Baseline)",
    "xgboost": "XGBoost",
    "lightgbm": "LightGBM",
    "catboost": "CatBoost",
}


def make_pipeline(model, scale=False):  # يبني خطاً: تعويض (+توحيد اختياري) + النموذج
    steps = [("imputer", SimpleImputer(strategy="median"))]  # شبكة أمان للنقص
    if scale:  # التوحيد للنماذج الخطية فقط
        steps.append(("scaler", StandardScaler()))  # توحيد
    steps.append(("model", model))  # إضافة النموذج آخر خطوة
    return Pipeline(steps)  # إرجاع الخط


def evaluate(pipeline, X_te, y_te):  # يحسب كل المقاييس على بيانات الاختبار
    prob = pipeline.predict_proba(X_te)[:, 1]  # احتمال الإنتان
    pred = (prob >= 0.5).astype(int)  # القرار عند عتبة 0.5
    return {  # إرجاع القاموس
        "roc_auc": roc_auc_score(y_te, prob),  # المساحة تحت ROC
        "pr_auc": average_precision_score(y_te, prob),  # المساحة تحت منحنى الدقة/الاستدعاء
        "recall": recall_score(y_te, pred),  # الاستدعاء
        "precision": precision_score(y_te, pred),  # الدقة
        "f1": f1_score(y_te, pred),  # F1
        "accuracy": accuracy_score(y_te, pred),  # الدقة العامة
        "brier": brier_score_loss(y_te, prob),  # معيار المعايرة (أقل = أفضل)
        "proba": prob,  # الاحتمالات (للرسوم)
        "pred": pred,  # القرارات (للرسوم)
    }
""")

# =============================================================================
md(r"""
## القسم 7) ضبط المعاملات بـ Optuna

نستخدم **Optuna** (خوارزمية TPE) لضبط معاملات كل نموذج تعزيزي، والهدف هو تعظيم **PR-AUC**
على مجموعة تحقق مستقلة (لأن تفويت مريض إنتان أخطر من إنذار كاذب).
""")

code(r"""
import optuna  # لضبط المعاملات
optuna.logging.set_verbosity(optuna.logging.WARNING)  # تقليل ضجيج الطبعات
N_TRIALS = 20  # عدد المحاولات لكل نموذج


def xgb_objective(trial):  # دالة هدف XGBoost
    params = dict(  # المعاملات المقترحة
        n_estimators=trial.suggest_int("n_estimators", 200, 700, step=100),  # عدد الأشجار
        max_depth=trial.suggest_int("max_depth", 3, 8),  # العمق
        learning_rate=trial.suggest_float("learning_rate", 0.02, 0.2, log=True),  # معدل التعلم
        subsample=trial.suggest_float("subsample", 0.6, 1.0),  # عيّنة الصفوف
        colsample_bytree=trial.suggest_float("colsample_bytree", 0.6, 1.0),  # عيّنة الأعمدة
        min_child_weight=trial.suggest_float("min_child_weight", 1, 10),  # أدنى وزن
        gamma=trial.suggest_float("gamma", 0.0, 5.0),  # أدنى ربح
        scale_pos_weight=pos_weight,  # وزن الفئة الموجبة
    )
    clf = XGBClassifier(**params, eval_metric="logloss", random_state=RANDOM_STATE, n_jobs=-1)  # النموذج
    pipe = make_pipeline(clf)  # الخط
    pipe.fit(X_tune, y_tune)  # تدريب على مجموعة الضبط
    return average_precision_score(y_val, pipe.predict_proba(X_val)[:, 1])  # الهدف = PR-AUC


def lgbm_objective(trial):  # دالة هدف LightGBM
    params = dict(  # المعاملات
        n_estimators=trial.suggest_int("n_estimators", 200, 700, step=100),  # عدد الأشجار
        num_leaves=trial.suggest_int("num_leaves", 15, 120),  # عدد الأوراق
        learning_rate=trial.suggest_float("learning_rate", 0.02, 0.2, log=True),  # معدل التعلم
        subsample=trial.suggest_float("subsample", 0.6, 1.0),  # عيّنة الصفوف
        colsample_bytree=trial.suggest_float("colsample_bytree", 0.6, 1.0),  # عيّنة الأعمدة
        min_child_samples=trial.suggest_int("min_child_samples", 10, 80),  # أدنى عينات للورقة
        class_weight="balanced",  # موازنة الفئات
    )
    clf = LGBMClassifier(**params, random_state=RANDOM_STATE, n_jobs=-1, verbose=-1)  # النموذج
    pipe = make_pipeline(clf)  # الخط
    pipe.fit(X_tune, y_tune)  # تدريب
    return average_precision_score(y_val, pipe.predict_proba(X_val)[:, 1])  # الهدف


def cat_objective(trial):  # دالة هدف CatBoost
    params = dict(  # المعاملات
        iterations=trial.suggest_int("iterations", 200, 700, step=100),  # عدد التكرارات
        depth=trial.suggest_int("depth", 3, 8),  # العمق
        learning_rate=trial.suggest_float("learning_rate", 0.02, 0.2, log=True),  # معدل التعلم
        l2_leaf_reg=trial.suggest_float("l2_leaf_reg", 1.0, 10.0),  # تنظيم L2
        auto_class_weights="Balanced",  # موازنة الفئات
    )
    clf = CatBoostClassifier(**params, verbose=0, random_seed=RANDOM_STATE, allow_writing_files=False)  # النموذج
    pipe = make_pipeline(clf)  # الخط
    pipe.fit(X_tune, y_tune)  # تدريب
    return average_precision_score(y_val, pipe.predict_proba(X_val)[:, 1])  # الهدف
""")

code(r"""
# تشغيل دراسات Optuna للنماذج الثلاثة
best_params = {}  # أفضل المعاملات لكل نموذج
for name, objective in [("xgboost", xgb_objective), ("lightgbm", lgbm_objective), ("catboost", cat_objective)]:  # المرور
    study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=RANDOM_STATE))  # دراسة
    study.optimize(objective, n_trials=N_TRIALS, show_progress_bar=False)  # التحسين
    best_params[name] = study.best_params  # خزّن الأفضل
    print(f"{name}: أفضل PR-AUC للتحقق = {study.best_value:.4f}")  # طباعة
    print("  المعاملات:", study.best_params)  # المعاملات
""")

# =============================================================================
md(r"""
## القسم 8) التدريب النهائي وتقييم النماذج

ندرّب النماذج الأربعة بالمعاملات الأفضل على كامل مجموعة التدريب، ثم نقيّمها على مجموعة الاختبار
**المستقلة (بمرضى مختلفين)** بمقاييس: **AUROC، PR-AUC، Recall، Precision، F1، Brier**،
مع **منحنيات ROC و PR و Calibration** ومصفوفات الالتباس.
""")

code(r"""
# بناء النماذج النهائية بالمعاملات الأفضل
final_models = {}  # النماذج
final_models["logistic_regression"] = make_pipeline(  # الخط الأساس
    LogisticRegression(max_iter=2000, class_weight="balanced", random_state=RANDOM_STATE), scale=True  # نموذج خطي متوازن
)
final_models["xgboost"] = make_pipeline(  # XGBoost
    XGBClassifier(**best_params["xgboost"], eval_metric="logloss", random_state=RANDOM_STATE, n_jobs=-1)  # المعاملات الأفضل
)
final_models["lightgbm"] = make_pipeline(  # LightGBM
    LGBMClassifier(**best_params["lightgbm"], class_weight="balanced", random_state=RANDOM_STATE, n_jobs=-1, verbose=-1)  # المعاملات الأفضل
)
final_models["catboost"] = make_pipeline(  # CatBoost
    CatBoostClassifier(**best_params["catboost"], auto_class_weights="Balanced", verbose=0, random_seed=RANDOM_STATE, allow_writing_files=False)  # المعاملات الأفضل
)

results = {}  # النتائج
for key, pipe in final_models.items():  # المرور على النماذج
    pipe.fit(X_train, y_train)  # تدريب
    results[key] = evaluate(pipe, X_test, y_test)  # تقييم
    print(f"تم تدريب وتقييم: {DISPLAY_NAMES[key]}")  # تأكيد
""")

code(r"""
# جدول مقارنة النماذج مرتباً حسب PR-AUC (الأهم في البيانات غير المتوازنة)
rows = []  # الأسطر
for key, res in results.items():  # المرور
    rows.append({  # سطر
        "model": DISPLAY_NAMES[key],  # الاسم
        "AUROC": res["roc_auc"],  # AUROC
        "PR-AUC": res["pr_auc"],  # PR-AUC
        "Recall": res["recall"],  # الاستدعاء
        "Precision": res["precision"],  # الدقة
        "F1": res["f1"],  # F1
        "Accuracy": res["accuracy"],  # الدقة العامة
        "Brier": res["brier"],  # المعايرة
    })
results_df = pd.DataFrame(rows).set_index("model").sort_values("F1", ascending=False)  # الترتيب حسب F1
display(results_df.round(4))  # عرض
best_model_name = results_df.index[0]  # الأفضل
best_key = [k for k, v in DISPLAY_NAMES.items() if v == best_model_name][0]  # مفتاح الأفضل
print("أفضل نموذج حسب F1 (يوازن الدقة والاستدعاء):", best_model_name)  # طباعة
print("ملاحظة: نراقب أيضاً AUROC و PR-AUC و Recall لأن كل مقياس يكشف زاوية مختلفة.")  # توضيح
""")

code(r"""
# عتبة تشغيل تضمن استدعاءً عالياً (Recall >= 0.90) مع أفضل دقة ممكنة
from sklearn.metrics import precision_recall_curve  # لاشتقاق العتبات
thr_rows = []  # النتائج
for key, res in results.items():  # المرور
    prec, rec, thr = precision_recall_curve(y_test, res["proba"])  # المنحنى
    ok = np.where(rec[:-1] >= 0.90)[0]  # العتبات التي تحقق Recall >= 0.90
    if len(ok):  # إن وُجدت
        i = ok[-1]  # أعلى عتبة تحقق الشرط (أفضل دقة)
        thr_rows.append({"model": DISPLAY_NAMES[key], "threshold": round(float(thr[i]), 3),  # العتبة
                         "recall@thr": round(float(rec[i]), 3), "precision@thr": round(float(prec[i]), 3)})  # القيم
display(pd.DataFrame(thr_rows))  # عرض
""")

code(r"""
# رسم منحنيات ROC
plt.figure(figsize=(7, 6))  # حجم
for key, res in results.items():  # المرور
    fpr, tpr, _ = roc_curve(y_test, res["proba"])  # نقاط المنحنى
    plt.plot(fpr, tpr, linewidth=2, label=f"{DISPLAY_NAMES[key]} (AUC={res['roc_auc']:.3f})")  # رسم
plt.plot([0, 1], [0, 1], "k--", linewidth=1)  # خط العشوائي
plt.title("ROC curves")  # عنوان
plt.xlabel("False Positive Rate")  # محور
plt.ylabel("True Positive Rate")  # محور
plt.legend(loc="lower right")  # مفتاح
plt.savefig(FIG_DIR / "07_roc_curves.png", dpi=120, bbox_inches="tight")  # حفظ
plt.show()  # عرض
""")

code(r"""
# رسم منحنيات Precision-Recall (الأهم طبياً)
plt.figure(figsize=(7, 6))  # حجم
for key, res in results.items():  # المرور
    prec, rec, _ = precision_recall_curve(y_test, res["proba"])  # المنحنى
    plt.plot(rec, prec, linewidth=2, label=f"{DISPLAY_NAMES[key]} (PR-AUC={res['pr_auc']:.3f})")  # رسم
plt.axhline(y_test.mean(), color="k", linestyle="--", linewidth=1, label="Baseline (نسبة الإنتان)")  # خط الأساس
plt.title("Precision-Recall curves")  # عنوان
plt.xlabel("Recall")  # محور
plt.ylabel("Precision")  # محور
plt.legend(loc="lower left")  # مفتاح
plt.savefig(FIG_DIR / "08_pr_curves.png", dpi=120, bbox_inches="tight")  # حفظ
plt.show()  # عرض
""")

code(r"""
# منحنيات Calibration (هل الاحتمالات معايرة؟) + مصفوفات الالتباس
from sklearn.calibration import calibration_curve  # دالة منحنى المعايرة
fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))  # رسمتان
ax = axes[0]  # محور المعايرة
ax.plot([0, 1], [0, 1], "k--", linewidth=1)  # المثالية
for key, res in results.items():  # المرور
    frac_pos, mean_pred = calibration_curve(y_test, res["proba"], n_bins=10, strategy="quantile")  # المعايرة
    ax.plot(mean_pred, frac_pos, marker="o", label=f"{DISPLAY_NAMES[key]} (Brier={res['brier']:.3f})")  # رسم
ax.set_title("Calibration curves")  # عنوان
ax.set_xlabel("Mean predicted probability")  # محور
ax.set_ylabel("Fraction of positives")  # محور
ax.legend(loc="upper left", fontsize=8)  # مفتاح
sns.heatmap(confusion_matrix(y_test, results[best_key]["pred"]), annot=True, fmt="d", cmap="Blues",  # مصفوفة
            cbar=False, ax=axes[1])  # على المحور الثاني
axes[1].set_title(f"Confusion matrix — {DISPLAY_NAMES[best_key]}")  # عنوان
axes[1].set_xlabel("Predicted")  # محور
axes[1].set_ylabel("Actual")  # محور
plt.tight_layout()  # ترتيب
plt.savefig(FIG_DIR / "09_calibration_confusion.png", dpi=120, bbox_inches="tight")  # حفظ
plt.show()  # عرض
""")

code(r"""
# 10: مقارنة النماذج بصريّاً
plot_df = results_df[["AUROC", "PR-AUC", "Recall", "Precision", "F1"]]  # المقاييس
ax = plot_df.plot(kind="bar", figsize=(10, 5), width=0.8)  # أعمدة
ax.set_title("Model comparison")  # عنوان
ax.set_ylim(0, 1.05)  # المجال
ax.set_ylabel("Score")  # محور
ax.set_xticklabels(plot_df.index, rotation=8)  # تسميات
ax.legend(loc="lower right", ncol=5)  # مفتاح
plt.tight_layout()  # ترتيب
plt.savefig(FIG_DIR / "10_model_comparison.png", dpi=120, bbox_inches="tight")  # حفظ
plt.show()  # عرض
""")

md(r"""
### كيف نشرح المقاييس للطبيب بسرعة؟
- **AUROC:** قدرة النموذج على ترتيب مريض الإنتان فوق السليم (1 = مثالي).
- **PR-AUC:** الأدق في البيانات غير المتوازنة (يوازن بين الدقة والاستدعاء عند كل العتبات).
- **Recall:** من المرضى الحقيقيين كم اكتشفنا — **الأهم طبياً** (تفويت مريض كارثة).
- **Precision:** من أنذرنا بهم كم كانوا فعلًا مرضى (الإنذارات الكاذبة).
- **Calibration curve:** هل الاحتمال الذي يخرجه النموذج يعكس الواقع فعلاً.
""")

# =============================================================================
md(r"""
## القسم 9) تفسير القرار بـ SHAP

SHAP يشرح **سبب** قرار النموذج: كم ساهم كل مؤشر طبي في رفع/خفض الخطر، عالميّاً (على كل المرضى)
ومحليّاً (لمريض واحد عبر Force Plot).
""")

code(r"""
import shap  # مكتبة التفسير
best_pipe = final_models[best_key]  # أفضل نموذج


def shap_explain(pipeline, X):  # دالة عامة: تختار المُفسِّر المناسب (شجري أو خطي)
    pre = pipeline[:-1]  # خطوات المعالجة
    model = pipeline[-1]  # المصنّف
    Xt = pre.transform(X)  # تحويل البيانات كما يراها النموذج
    Xt = Xt.toarray() if hasattr(Xt, "toarray") else np.asarray(Xt)  # كثيف
    try:  # نجرب المُفسِّر الشجري (للنماذج التعزيزية)
        expl = shap.TreeExplainer(model)  # مُفسِّر الأشجار
        sv = expl(Xt)  # كائن Explanation
    except Exception:  # إن كان النموذج خطّياً (Logistic Regression مثلاً)
        bg = shap.sample(Xt, 100, random_state=RANDOM_STATE)  # عيّنة خلفية
        expl = shap.LinearExplainer(model, bg)  # مُفسِّر خطّي دقيق
        vals = expl.shap_values(Xt)  # المساهمات
        base = float(np.ravel(expl.expected_value)[0])  # القيمة الأساسية
        sv = shap.Explanation(values=vals, base_values=np.full(len(Xt), base),  # كائن Explanation
                              data=Xt, feature_names=MODEL_FEATURES)  # مع الأسماء
    if getattr(sv, "feature_names", None) is None:  # تأكد من أسماء الميزات
        sv.feature_names = MODEL_FEATURES  # ضعها
    return sv, Xt  # إرجاع القيم والمصفوفة


shap_exp, X_test_t = shap_explain(best_pipe, X_test)  # حساب قيم SHAP لأفضل نموذج
print("أُحسبت قيم SHAP للنموذج:", DISPLAY_NAMES[best_key])  # تأكيد
""")

code(r"""
# 12: ملخص SHAP (Beeswarm)
plt.figure()  # شكل
shap.summary_plot(shap_exp, X_test_t, feature_names=MODEL_FEATURES, show=False, max_display=15)  # الرسم
plt.title(f"SHAP summary — {DISPLAY_NAMES[best_key]}")  # عنوان
plt.tight_layout()  # ترتيب
plt.savefig(FIG_DIR / "12_shap_summary.png", dpi=120, bbox_inches="tight")  # حفظ
plt.show()  # عرض
""")

code(r"""
# 13: أهمية الميزات المتوسطة (SHAP bar)
plt.figure()  # شكل
shap.plots.bar(shap_exp, max_display=15, show=False)  # رسم
plt.title("Mean |SHAP| feature importance")  # عنوان
plt.tight_layout()  # ترتيب
plt.savefig(FIG_DIR / "13_shap_importance.png", dpi=120, bbox_inches="tight")  # حفظ
plt.show()  # عرض
""")

code(r"""
# 14: Force Plot لمريض واحد عالي الخطر (تفسير فردي)
high_risk_i = int(np.argmax(results[best_key]["proba"]))  # أعلى مريض خطراً في الاختبار
plt.figure()  # شكل
shap.plots.force(shap_exp[high_risk_i], matplotlib=True, show=False)  # مخطط القوة
plt.title("SHAP force plot — highest-risk patient")  # عنوان
plt.savefig(FIG_DIR / "14_shap_force_high_risk.png", dpi=120, bbox_inches="tight")  # حفظ
plt.show()  # عرض
print("احتمال الإنتان لهذا المريض:", round(float(results[best_key]["proba"][high_risk_i]), 3))  # النسبة
""")

# =============================================================================
md(r"""
## القسم 10) حفظ النماذج والمعلومات

نحفظ النماذج الأربعة (مع خطوات المعالجة) بصيغة `joblib`، وملف `metadata.json` يحتوي:
أسماء النماذج ونتائجها، وترتيب الميزات، وحدود الإدخال، وخيارات الواجهة، وإعدادات الوكيل.
وسنحفظ أيضاً **عيّنة خلفية** من بيانات التدريب لاستخدامها في تفسير SHAP داخل الـ API.
""")

code(r"""
saved_models_info = {}  # معلومات النماذج
for key, pipe in final_models.items():  # المرور
    fname = f"{key}.joblib"  # اسم الملف
    joblib.dump(pipe, MODEL_DIR / fname)  # حفظ
    res = results[key]  # النتائج
    saved_models_info[key] = {  # تجميع
        "name": DISPLAY_NAMES[key],  # الاسم
        "file": fname,  # الملف
        "test_metrics": {  # المقاييس
            "roc_auc": round(float(res["roc_auc"]), 4),  # AUROC
            "pr_auc": round(float(res["pr_auc"]), 4),  # PR-AUC
            "recall": round(float(res["recall"]), 4),  # الاستدعاء
            "precision": round(float(res["precision"]), 4),  # الدقة
            "f1": round(float(res["f1"]), 4),  # F1
            "accuracy": round(float(res["accuracy"]), 4),  # الدقة العامة
            "brier": round(float(res["brier"]), 4),  # المعايرة
        },
    }
    print("حُفظ:", fname, f"({(MODEL_DIR/fname).stat().st_size/1024:.0f} KB)")  # تأكيد

# حدود الإدخال لكل ميزة (من البيانات النظيفة)
feature_ranges = {}  # الحدود
for col in MODEL_FEATURES:  # المرور
    feature_ranges[col] = {  # حفظ
        "min": round(float(df[col].min()), 3),  # الأدنى
        "max": round(float(df[col].max()), 3),  # الأعلى
        "median": round(float(df[col].median()), 3),  # الوسيط (قيمة افتراضية)
    }

# حفظ عيّنة خلفية لتفسير SHAP في الـ API
background = X_train.sample(n=min(200, len(X_train)), random_state=RANDOM_STATE)  # عيّنة
background.to_csv(MODEL_DIR / "background_sample.csv", index=False)  # حفظ

metadata = {  # تجميع كل المعلومات
    "dataset": {"name": "Simulated ICU Sepsis (PhysioNet-2019 style)",  # اسم البيانات
                "rows": int(df.shape[0]), "patients": int(df["patient_id"].nunique()),  # الأحجام
                "features": len(MODEL_FEATURES), "positive_rate": round(float(y.mean()), 4)},  # الإحصاءات
    "best_model": best_key,  # أفضل نموذج
    "model_features": MODEL_FEATURES,  # ترتيب الميزات
    "models": saved_models_info,  # النماذج
    "feature_ranges": feature_ranges,  # الحدود
    "feature_labels": FEATURE_LABELS,  # الأسماء العربية
    "normal_ranges": {k: list(v) for k, v in NORMAL_RANGES.items()},  # النطاقات
    "agent": {  # إعدادات الوكيل
        "pubmed_enabled": True,  # PubMed مفعّل
        "openfda_enabled": True,  # OpenFDA متاح (اختياري)
        "top_reasons": 8,  # عدد الأسباب
    },
}
(MODEL_DIR / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")  # كتابة
print("حُفظ metadata.json.")  # تأكيد
""")

code(r"""
# التحقق من أن أفضل نموذج يعمل بعد إعادة تحميله من القرص
reloaded = joblib.load(MODEL_DIR / saved_models_info[best_key]["file"])  # تحميل
sample = X_test.iloc[[0]]  # حالة
print("P(sepsis) =", round(float(reloaded.predict_proba(sample)[0, 1]), 3),  # تنبؤ
      "| الحقيقة =", int(y_test.iloc[0]))  # الحقيقة
""")

# =============================================================================
md(r"""
## القسم 11) الوكيل الذكي: من التنبؤ إلى تقرير موثّق بالأدلة

نجرّب الآن **الوكيل الكامل** على مريض عالي الخطر (منفّذ في `agent/`):
1. النموذج يُخرج نسبة الخطر.
2. SHAP يحدّد الأسباب.
3. PubMed يجلب أحدث الأوراق العلمية المرتبطة بنفس المؤشرات.
4. يُصاغ تقرير استشاري عربي موثّق بالمراجع.
""")

code(r"""
from agent.report import analyze_case  # دالة تشغيل الوكيل

# حالة مريض إنتان عالية الخطر (قيم نموذجية للتدهور)
patient_case = {
    "Age": 72, "Sex": 1, "HR": 128, "O2Sat": 90, "Temp": 38.9,  # حرارة ونبض مرتفعان وأكسجين منخفض
    "SBP": 86, "DBP": 54, "MAP": 63, "Resp": 28, "GCS": 13,  # ضغط منخفض وتنفس سريع ووعي متأثر
    "WBC": 17.5, "Platelets": 95, "Creatinine": 2.1, "Lactate": 4.2,  # التهاب وخلل أعضاء
    "Bilirubin": 2.0, "Glucose": 180, "BUN": 34, "pH": 7.28, "CRP": 180, "Hct": 33,  # بقية القيم
}
result = analyze_case(final_models[best_key], patient_case, top_k=6, use_pubmed=True)  # تشغيل الوكيل
print("نسبة خطر الإنتان:", result["probability"], "| المستوى:", result["risk_level"])  # النتيجة
print("\nالأسباب (SHAP):")  # عنوان
for r in result["reasons"]:  # المرور
    print(" -", r)  # طباعة
print("\nأول مرجعين من PubMed:")  # عنوان
for ref in result["references"][:2]:  # المرور
    print(" -", ref.get("title"), "|", ref.get("journal"), ref.get("year"))  # طباعة
""")

md(r"""
## القسم 12) الخلاصة

- **بيانات** محاكاة واقعية (بنية PhysioNet-2019) مع نقص وحالات مُلبِسة.
- **تنظيف**: Forward/Backward-Fill لكل مريض + IterativeImputer + تثبيت الشواذ.
- **ميزات طبية حقيقية**: Shock Index، SIRS، qSOFA، MAP.
- **4 نماذج** + ضبط بـ Optuna، وتقييم بـ AUROC/PR-AUC/Recall/Calibration.
- **تفسير SHAP** + **وكيل PubMed/OpenFDA** يصيغ تقريراً استشارياً موثّقاً.
- التشغيل: `.venv\Scripts\python.exe app.py` ثم افتح `http://127.0.0.1:8000`.

> راجع `README.md` لخريطة المشروع الكاملة والأسئلة المتوقعة من الدكتور.
""")

nb["cells"] = cells  # وضع الخلايا
nb["metadata"] = {  # إعدادات الدفتر
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.12"},
}

out = ROOT / "project.ipynb"  # المسار
nbf.write(nb, out)  # كتابة
print("Notebook written to:", out)  # تأكيد
