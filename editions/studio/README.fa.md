<div dir="rtl" align="right">

# SubForge FA — نسخه ۲: استودیو (`subforge-fa-studio`)

[🇬🇧 **English Guide**](README.md) | [⬅️ **بازگشت به صفحه اصلی و مقایسه ۳ نسخه**](../../README.fa.md)

نسخه **استودیو (Studio)** بهترین انتخاب برای **۸۰٪ کاربران و ایجنت‌ها**ست. این نسخه تمام موتورهای حرفه‌ای استودیویی (ممیزی ۱۴ مرحله‌ای ضدتوهم، ویراستار Virastar، کالیبراسیون FFT عربی/فرانسوی، بازیابی هاردساب، قفل واژه‌نامه `bible.json`، پزشک زیرنویس `repair` و مدیریت فصل سریال `batch`) را **بدون هیچ نیازی به فایل ویدیو، FFmpeg یا Whisper** ارائه می‌دهد.

---

## چرا نسخه استودیو؟
- فایل‌های زیرنویس (`.srt`، `.vtt` یا `.ass`) را دارید و نیازی به تحلیل صوتی فایل فیلم ندارید.
- می‌خواهید کیفیت واقعی **۱۰ از ۱۰** بگیرید (آشکارساز خوشه‌های توهم `DRIFT_CLUSTER`، میکروچانک‌های ۶۰ خطی، `validate-chunk` زیر ۵۰ میلی‌ثانیه، بالانسر زبانی خطوط، خروجی `.srt`/`.vtt`/`.ass` و پشتیبانی از فصل کامل سریال) ولی نمی‌خواهید درگیر نصب ابزارهای سنگین ویدیو و هوش مصنوعی صوتی شوید.

## پیش‌نیازهای سبک
```bash
pip install -r requirements.txt
# فقط سه پکیج سبک: numpy, scipy, charset-normalizer
```
*(بدون نیاز به FFmpeg، FFprobe، PyTorch یا Whisper!)*

---

## راهنمای سریع (`studio_cli.py`)
```bash
# ۱. ساخت ورک‌پک صفر-حذف + کالیبراسیون FFT عربی/فرانسوی + میکروچانک‌های ۶۰ خطی
python scripts/studio_cli.py prepare --en "movie.en.srt" --ar "movie.ar.srt" --fr "movie.fr.srt" --out "workpack"

# ۲. اعتبارسنجی لحظه‌ای هر چانک و مشاهده وضعیت پیشرفت
python scripts/studio_cli.py validate-chunk --workpack "workpack" --chunk 1
python scripts/studio_cli.py status --workpack "workpack"

# ۳. ساخت تک‌فایل خروجی تمیز و ممیزی ۱۴ مرحله‌ای استودیو
python scripts/studio_cli.py build --workpack "workpack" --out "movie.en.fa.srt"
python scripts/studio_cli.py verify "movie.en.fa.srt" --workpack "workpack" --report "workpack/qa_review.md"

# ۴. پزشک مستقل زیرنویس و حالت فصل سریال
python scripts/studio_cli.py repair --in "messy.fa.srt" --out "clean.fa.srt" --fps-from 25 --fps-to 23.976
python scripts/studio_cli.py batch prepare --dir "./Season01" --out "./season1_wp"
```

اگر نسخه بدون هیچ پیش‌نیاز خارجی می‌خواهید، **[نسخه ۱: کلاسیک](../classic/README.fa.md)** را ببینید؛ و اگر فایل ویدیو (`.mkv`/`.mp4`) دارید و می‌خواهید سینک صوتی هم بررسی یا تعمیر شود، از **[نسخه ۳: سینما](../cinema/README.fa.md)** استفاده کنید.

</div>
