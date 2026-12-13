<div dir="rtl" align="right">

<div align="center">

# SubForge FA

**اسکیل استودیویی ترجمه، بومی‌سازی، همگام‌سازی صوتی و کنترل کیفیت ۱۴ مرحله‌ای زیرنویس فارسی**

[![Release](https://img.shields.io/github/v/release/POuRIos/subforge-fa?style=for-the-badge&color=0ea5e9)](https://github.com/POuRIos/subforge-fa/releases)
[![CI](https://img.shields.io/github/actions/workflow/status/POuRIos/subforge-fa/ci.yml?branch=main&style=for-the-badge&label=CI)](https://github.com/POuRIos/subforge-fa/actions)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-22c55e?style=for-the-badge)](LICENSE)

[🇬🇧 **English README**](README.md) | 🇮🇷 **فارسی**

</div>

---

## چرا ترجمه‌های معمولی هوش مصنوعی نمره ۷ از ۱۰ می‌گیرند — و SubForge FA چطور به ۱۰ از ۱۰ می‌رسد؟

این پروژه دقیقاً برای حذف خطاهای واقعی و تکرارشونده‌ی ترجمه زیرنویس با هوش مصنوعی طراحی شده است:

| خطای رایج در زیرنویس‌های معمولی | راه‌حل مهندسی‌شده در SubForge FA |
| :--- | :--- |
| **نامتقارن شدن تایم‌لاین و اختلاف نسخه (Cut)** | **موتور دوتایی سینک صوتی:** حالت سریع Zero-ML (`vad` با FFT باند صدای انسان در ۳ ثانیه) + حالت دقیق `whisper` ۵ نقطه‌ای با جست‌وجوی دودویی محل برش + استخراج مستقیم زیرنویس از MKV. |
| **توهم و جاافتادن دیالوگ در میانه فیلم** | خرد کردن به **میکروچانک‌های حداکثر ۶۰ خطی** با پنجره زمینه ۵ خطی، اعتبارسنجی لحظه‌ای زیر ۵۰ میلی‌ثانیه (`validate-chunk`) و **آشکارساز پنجره لغزنده توهم (`DRIFT_CLUSTER`)**. |
| **ناپدید شدن دیالوگ روی تلویزیون و پلیرها** | قفل تکمیل بودن ۱ به ۱ (در صورت حذف حتی یک خط خروجی نمی‌سازد)، پالایش جراحی SDH با حفظ ترانه‌ها (`♪`) و ایتالیک (`<i>`)، خروجی **Clean UTF-8 بدون BOM**، نشانگرهای BiDi RTL و حذف هم‌پوشانی هم‌لایه. |
| **خطوط طولانی ۹۰ کاراکتری و سرعت خواندن غیرممکن** | **بالانسر زبانی خطوط فارسی** (سقف ۴۲ کاراکتر، حداکثر ۲ خط، بدون شکستن وسط حروف اضافه و کسره) + قابلیت `--comfort-timing`. |
| **تغییر املای اسم‌ها و پاورقی‌های آماتوری** | قفل واژه‌نامه **`bible.json`**، ماتریس `تو`/`شما`، ویراستار فارسی **Virastar** (اصلاح خودکار نیم‌فاصله‌ها) و ممنوعیت یادداشت مترجم داخل `[...]` و `(...)`. |

---

## پیش‌نیازها (Prerequisites)

| ابزار | کاربرد | وضعیت |
| :--- | :--- | :--- |
| **Python 3.10+** | هسته پایپلاین (`numpy`, `scipy`, `charset-normalizer`) | **اجباری** |
| **FFmpeg و FFprobe** | بررسی استریم‌های ویدیو، استخراج زیرنویس از MKV و سینک صوتی `vad` | **پیشنهادی** (برای سینک ویدیو ضروری) |
| **OpenAI Whisper** | تطبیق کلمه‌به‌کلمه و پیدا کردن محل دقیق اختلاف نسخه (`pip install subforge-fa[whisper]`) | اختیاری |
| **فونت Vazirmatn** | رندر تمیز و استاندارد هنگام خروجی گرفتن با فرمت `.ass` | اختیاری |

---

## نصب و راه‌اندازی

### روش ۱: نصب به‌عنوان اسکیل روی ایجنت‌های هوش مصنوعی (Antigravity / Claude Code / Cursor)
۱. فایل `persian-subtitle-translator-v1.0.0.skill` یا `subforge-fa-v1.0.0-skill.zip` را از بخش [Releases گیت‌هاب](https://github.com/POuRIos/subforge-fa/releases) دانلود کنید.
۲. پوشه `persian-subtitle-translator/` را در مسیر اسکیل‌های ایجنت خود کپی کنید:
   - **Antigravity:** `~/.gemini/config/skills/persian-subtitle-translator`
   - **Claude Code:** `~/.claude/skills/persian-subtitle-translator`
   - **Cursor / پروژه:** `.cursor/skills/persian-subtitle-translator` یا `.agents/skills/persian-subtitle-translator`
۳. پیش‌نیازهای پایتون را نصب کنید:
```bash
pip install -r requirements.txt
# اختیاری برای فعال‌سازی Whisper:
pip install -r requirements-whisper.txt
```

### روش ۲: نصب مستقیم دستور خط فرمان `subforge`
```bash
git clone https://github.com/POuRIos/subforge-fa.git
cd subforge-fa
pip install -e .
subforge --version
```

---

## راهنمای سریع دستورات (`subforge`)

### ۱. بررسی ویدیو و همگام‌سازی صوتی
```bash
# نمایش ترک‌های صوتی و زیرنویس‌های داخل فایل MKV/MP4
subforge inspect "movie.mkv"

# بررسی سینک صوتی (auto به‌صورت خودکار از Whisper یا در نبودش از VAD استفاده می‌کند)
subforge sync --video "movie.mkv" --srt "movie.en.srt" --mode auto --apply --out "workpack/en.synced.srt"
```

### ۲. ساخت ورک‌پک (کالیبراسیون FFT عربی/فرانسوی + بازیابی هاردساب)
```bash
subforge prepare --en "movie.en.srt" --ar "movie.ar.srt" --fr "movie.fr.srt" --out "workpack" --chunk-size 60
```

### ۳. کنترل لحظه‌ای هر چانک و وضعیت پیشرفت
```bash
subforge validate-chunk --workpack "workpack" --chunk 1
subforge status --workpack "workpack"
```

### ۴. ساخت نهایی و ممیزی ۱۴ مرحله‌ای استودیویی
```bash
subforge build --workpack "workpack" --out "movie.en.fa.srt"
subforge verify "movie.en.fa.srt" --workpack "workpack" --report "workpack/qa_review.md"
```

### ۵. پزشک مستقل زیرنویس (`repair`)
برای تعمیر زیرنویس‌های خراب قدیمی (حذف BOM و انکدینگ `cp1256`، تبدیل حروف عربی، اصلاح نیم‌فاصله، شکست خط، حذف هم‌پوشانی و تبدیل فریم‌ریت `25 -> 23.976`):
```bash
subforge repair --in "messy.fa.srt" --out "clean.fa.srt" --fps-from 25 --fps-to 23.976 --comfort-timing
```

### ۶. حالت فصل کامل سریال (`batch`)
```bash
subforge batch prepare --dir "./Season01" --out "./season1_workpack"
subforge batch status --workpack-root "./season1_workpack"
subforge batch verify --dir "./Season01" --workpack-root "./season1_workpack"
```

---

## خلاصه گیت‌های ۱۴گانه کنترل کیفیت (Studio Score 0–100)
۱. **G1** انکدینگ Clean UTF-8 بدون BOM | ۲. **G2** سلامت ساختار SRT، یکنواختی زمان و نبود هم‌پوشانی هم‌لایه | ۳. **G3** پوشش ۱۰۰٪ BiDi RTL (`\u202B...\u202C`) | ۴. **G4** حذف نام گویندگان بدون خطای کاذب روی دونقطه دیالوگ | ۵. **G5** الفبای خالص فارسی (صفر `ي`/`ك`) | ۶. **G6** انطباق ۱ به ۱ تعداد و زمان شروع بلوک‌ها | ۷. **G7** آشکارساز ضدتوهم پنجره لغزنده (`DRIFT_CLUSTER` و `ENTITY_DROP`) | ۸. **G8** قفل واژه‌نامه `bible.json` | ۹. **G9** خوانایی، حداکثر ۲ خط، سقف ۴۵ کاراکتر و CPS ≤ 24 | ۱۰. **G10** ممنوعیت پاورقی مترجم `[...]`/`(...)` | ۱۱. **G11** حفظ ایتالیک (`<i>`) و ترانه (`♪`) | ۱۲. **G12** ویراستار نیم‌فاصله و تکرار سهوی | ۱۳. **G13** یکدستی لحن و نبود کلمات لاتین جاافتاده | ۱۴. **G14** کنترل بلوک‌های برق‌آسا (`<450ms`) و چسبیده (`>10s`).

---

## مستندات تکمیلی
- [معماری سیستم (Architecture)](docs/architecture.md)
- [مشخصات کامل گیت‌های ۱۴گانه (QA Gates)](docs/qa-gates.md)
- [راهنمای دستورات CLI (فارسی)](docs/cli-reference.fa.md) | [CLI Reference (English)](docs/cli-reference.md)
- [کتابچه بومی‌سازی زیرنویس فارسی](skills/persian-subtitle-translator/references/localization-playbook.md)
- [تغییرات نسخه (CHANGELOG)](CHANGELOG.md) • [مشارکت (CONTRIBUTING)](CONTRIBUTING.md)

## مجوز انتشار
منتشر شده تحت مجوز [MIT License](LICENSE).

</div>
