# سكربت مساعد لتنفيذ الـ Notebook وحفظ المخرجات داخله (يُشغَّل مرة واحدة عند البناء)
from pathlib import Path

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parent.parent  # مجلد المشروع
nb_path = ROOT / "project.ipynb"  # مسار الدفتر

nb = nbformat.read(nb_path, as_version=4)  # قراءة الدفتر
client = NotebookClient(  # منفّذ الدفتر
    nb,
    timeout=2400,  # أقصى مدة لكل خلية (الثواني) — التدريب وOptuna يستغرقان وقتاً
    kernel_name="python3",  # نواة Jupyter
    resources={"metadata": {"path": str(ROOT)}},  # التنفيذ من داخل مجلد المشروع
)
client.execute()  # تنفيذ جميع الخلايا بالترتيب
nbformat.write(nb, nb_path)  # حفظ الدفتر مع المخرجات
print("Notebook executed and saved successfully.")
