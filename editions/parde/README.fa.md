<div dir="rtl" align="right">

# SubForge FA — پرده (`subforge-parde`)

[English](README.md) | [بازگشت به صفحه اصلی](../../README.fa.md)

**پرده (Parde)** کامل‌ترین نسخه **SubForge FA** برای کار هم‌زمان با فایل فیلم، صدا و زیرنویس است. این نسخه علاوه بر تمام امکانات **ویراست** (ممیزی ۱۴ گیت، نرمال‌ساز Virastar، قفل `bible.json`، تعمیر زیرنویس و حالت سریال)، مجهز به **موتور دوتایی همگام‌سازی صوتی** است تا پیش از ترجمه خط اول، سینک زیرنویس با صدای واقعی فیلم قفل شود.

## چه زمانی «پرده» انتخاب بهتری است؟
- فایل ویدیوی فیلم (`.mkv` یا `.mp4`) را در اختیار دارید.
- با فیلم‌هایی سروکار دارید که **اختلاف فریم‌ریت (`25 ↔ 23.976`)**، **شیفت اول فیلم** یا **اختلاف نسخه وسط فیلم (Theatrical در برابر Unrated)** دارند.
- می‌خواهید زیرنویس‌های نهفته داخل فایل‌های MKV را با یک دستور بررسی و استخراج کنید.

## پیش‌نیازها و نصب
۱. **پکیج‌های پایتون:**
```bash
pip install -r requirements.txt
# اختیاری برای فعال‌سازی Whisper (تطبیق کلمه‌به‌کلمه و کشف محل برش نسخه):
pip install -r requirements-whisper.txt
```
۲. **نصب FFmpeg و FFprobe:**
- **ویندوز:** `winget install Gyan.FFmpeg`
- **مک:** `brew install ffmpeg`
- **اوبونتو/دبیان:** `sudo apt update && sudo apt install -y ffmpeg`

## مقایسه دو موتور صوتی: `vad` در برابر `whisper`
| موتور | نحوه عملکرد | سرعت | پیش‌نیاز اضافه | بهترین کاربرد |
| :--- | :--- | :---: | :---: | :--- |
| **`--mode vad`** | استخراج انرژی باند گفتار (۳۰۰–۳۴۰۰ هرتز) با FFmpeg + همبستگی FFT | **~۳ ثانیه** | ندارد (فقط FFmpeg + SciPy) | شیفت ثابت و تبدیل فریم‌ریت در هر زبانی |
| **`--mode whisper`** | پیاده‌سازی ۵ نقطه‌ای گفتار + `--repair-piecewise` جست‌وجوی دودویی محل برش | ~۳۰–۶۰ ثانیه | `openai-whisper` | تطبیق کلمه‌به‌کلمه و اختلاف نسخه وسط فیلم |
| **`--mode auto`** | در صورت نصب بودن از Whisper و در غیر این صورت از VAD استفاده می‌کند | خودکار | خودکار | حالت پیش‌فرض |

## اجرای سریع
```bash
# فاز ۰: بررسی ترک‌های MKV و قفل سینک صوتی فایل انگلیسی
python scripts/subforge_cli.py inspect "movie.mkv"
python scripts/subforge_cli.py sync --video "movie.mkv" --srt "movie.en.srt" --mode auto --apply --out "workpack/en.synced.srt"

# فاز ۱: ساخت ورک‌پک + کالیبراسیون FFT عربی/فرانسوی + بازیابی هاردساب
python scripts/subforge_cli.py prepare --en "workpack/en.synced.srt" --ar "movie.ar.srt" --fr "movie.fr.srt" --out "workpack"

# فاز ۲: ترجمه چانک‌های ۶۰ خطی و اعتبارسنجی لحظه‌ای
python scripts/subforge_cli.py validate-chunk --workpack "workpack" --chunk 1

# فاز ۳ تا ۵: ساخت تک‌فایل خروجی و ممیزی ۱۴ گیت
python scripts/subforge_cli.py build --workpack "workpack" --out "movie.en.fa.srt"
python scripts/subforge_cli.py verify "movie.en.fa.srt" --workpack "workpack" --report "workpack/qa_review.md"
```

</div>
