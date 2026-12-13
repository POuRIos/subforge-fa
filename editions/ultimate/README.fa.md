<div dir="rtl" align="right">

# SubForge FA — نسخه ۳: آلتیمیت (`persian-subtitle-ultimate`)

[🇬🇧 **English Guide**](README.md) | [⬅️ **بازگشت به صفحه اصلی و مقایسه ۳ نسخه**](../../README.fa.md)

نسخه **آلتیمیت (Ultimate)** کامل‌ترین موتور سینمایی **SubForge FA** است. این نسخه علاوه بر تمام امکانات نسخه **Standard** (ممیزی ۱۴ مرحله‌ای، ویراستار Virastar، قفل `bible.json`، پزشک زیرنویس و حالت سریال)، مجهز به **موتور دوتایی همگام‌سازی صوتی با فایل ویدیو** است تا پیش از ترجمه حتی یک خط، از سینک میلی‌ثانیه‌ای زیرنویس با صدای واقعی فیلم مطمئن شوید.

---

## نسخه آلتیمیت مناسب چه کسانی است؟
- کاربرانی که فایل ویدیوی فیلم (`.mkv` یا `.mp4`) را در اختیار دارند و می‌خواهند **صفر درصد خطای سینک** داشته باشند.
- فیلم‌هایی که دچار **تغییر فریم‌ریت (`25 ↔ 23.976`)**، **شیفت زمانی** یا **اختلاف نسخه وسط فیلم (Theatrical در برابر Unrated)** هستند.
- استخراج سریع زیرنویس‌های نهفته داخل فایل‌های MKV بدون نیاز به ابزارهای جانبی.

## پیش‌نیازها و نصب
۱. **پکیج‌های پایتون:**
```bash
pip install -r requirements.txt
# اختیاری برای فعال‌سازی Whisper (تطبیق کلمه‌به‌کلمه و پیدا کردن محل برش نسخه):
pip install -r requirements-whisper.txt
```
۲. **نصب FFmpeg و FFprobe (ضروری برای سینک صوتی):**
- **ویندوز:** `winget install Gyan.FFmpeg`
- **مک:** `brew install ffmpeg`
- **اوبونتو/دبیان:** `sudo apt update && sudo apt install -y ffmpeg`

---

## مقایسه دو موتور صوتی: `vad` در برابر `whisper`

| موتور | نحوه عملکرد | سرعت | پیش‌نیاز اضافه | بهترین کاربرد |
| :--- | :--- | :---: | :---: | :--- |
| **`--mode vad`** | استخراج انرژی باند صدای انسان (۳۰۰–۳۴۰۰ هرتز) با FFmpeg + همبستگی FFT | **~۳ ثانیه** | ندارد (فقط FFmpeg + SciPy) | شیفت ثابت و تبدیل فریم‌ریت در **هر زبانی** |
| **`--mode whisper`** | پیاده‌سازی ۵ نقطه‌ای گفتار + `--repair-piecewise` جست‌وجوی دودویی محل برش | ~۳۰–۶۰ ثانیه | `openai-whisper` | تطبیق قطعی کلمه‌به‌کلمه و **اختلاف نسخه Theatrical/Unrated** |
| **`--mode auto`** | در صورت نصب بودن از Whisper و در غیر این صورت از VAD استفاده می‌کند | خودکار | خودکار | حالت پیش‌فرض پیشنهادی |

---

## اجرای سریع در ۶ فاز استودیویی
```bash
# فاز ۰: بررسی ترک‌های MKV و قفل سینک صوتی فایل انگلیسی
python scripts/subforge_cli.py inspect "movie.mkv"
python scripts/subforge_cli.py sync --video "movie.mkv" --srt "movie.en.srt" --mode auto --apply --out "workpack/en.synced.srt"

# فاز ۱: ساخت ورک‌پک + کالیبراسیون FFT عربی/فرانسوی + بازیابی هاردساب
python scripts/subforge_cli.py prepare --en "workpack/en.synced.srt" --ar "movie.ar.srt" --fr "movie.fr.srt" --out "workpack"

# فاز ۲: ترجمه میکروچانک‌های ۶۰ خطی و اعتبارسنجی لحظه‌ای
python scripts/subforge_cli.py validate-chunk --workpack "workpack" --chunk 1

# فاز ۳ تا ۵: ساخت تک‌فایل خروجی تمیز و ممیزی ۱۴ مرحله‌ای استودیو
python scripts/subforge_cli.py build --workpack "workpack" --out "movie.en.fa.srt"
python scripts/subforge_cli.py verify "movie.en.fa.srt" --workpack "workpack" --report "workpack/qa_review.md"
```

</div>
