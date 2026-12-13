<div dir="rtl" align="right">

# SubForge FA — ویراست (`subforge-virast`)

[English](README.md) | [بازگشت به صفحه اصلی](../../README.fa.md)

**ویراست (Virast)** نسخه تخصصی کار با فایل‌های زیرنویس در **SubForge FA** است. این نسخه تمام موتورهای ممیزی ۱۴ مرحله‌ای ضدتوهم، نرمال‌ساز Virastar، کالیبراسیون FFT عربی/فرانسوی، بازیابی هاردساب، قفل واژه‌نامه `bible.json`، تعمیر زیرنویس (`repair`) و مدیریت فصل سریال (`batch`) را **بدون نیاز به فایل ویدیو، FFmpeg یا Whisper** ارائه می‌دهد.

## چرا ویراست؟
- فایل‌های زیرنویس (`.srt`، `.vtt` یا `.ass`) را دارید و نیازی به تحلیل صوتی فایل فیلم ندارید.
- می‌خواهید آشکارساز خوشه‌های توهم (`DRIFT_CLUSTER`)، چانک‌های ۶۰ خطی، اعتبارسنجی زیر ۵۰ میلی‌ثانیه، شکست هوشمند خطوط، خروجی `.srt`/`.vtt`/`.ass` و یکدستی کامل یک فصل سریال را بدون نصب ابزارهای سنگین ویدیویی داشته باشید.

## پیش‌نیازها
```bash
pip install -r requirements.txt
# فقط سه پکیج سبک: numpy, scipy, charset-normalizer
```

## راهنمای سریع (`virast_cli.py`)
```bash
# ۱. ساخت ورک‌پک + کالیبراسیون FFT عربی/فرانسوی + چانک‌های ۶۰ خطی
python scripts/virast_cli.py prepare --en "movie.en.srt" --ar "movie.ar.srt" --fr "movie.fr.srt" --out "workpack"

# ۲. اعتبارسنجی لحظه‌ای هر چانک و مشاهده وضعیت پیشرفت
python scripts/virast_cli.py validate-chunk --workpack "workpack" --chunk 1
python scripts/virast_cli.py status --workpack "workpack"

# ۳. ساخت تک‌فایل خروجی و ممیزی ۱۴ گیت
python scripts/virast_cli.py build --workpack "workpack" --out "movie.en.fa.srt"
python scripts/virast_cli.py verify "movie.en.fa.srt" --workpack "workpack" --report "workpack/qa_review.md"

# ۴. تعمیر زیرنویس خراب و حالت فصل سریال
python scripts/virast_cli.py repair --in "messy.fa.srt" --out "clean.fa.srt" --fps-from 25 --fps-to 23.976
python scripts/virast_cli.py batch prepare --dir "./Season01" --out "./season1_wp"
```

اگر نسخه بدون هیچ پیش‌نیاز خارجی می‌خواهید، **[ساده (Sade)](../sade/README.fa.md)** را ببینید؛ و اگر فایل ویدیو (`.mkv`/`.mp4`) دارید و سینک صوتی می‌خواهید، از **[پرده (Parde)](../parde/README.fa.md)** استفاده کنید.

</div>
