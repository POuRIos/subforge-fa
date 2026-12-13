<div dir="rtl" align="right">

<p align="center">
  <img src="assets/hero-banner.png" alt="SubForge FA — ترجمه، سینک صوتی و ویراستاری زیرنویس فارسی" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/POuRIos/subforge-fa/releases"><img src="https://img.shields.io/github/v/release/POuRIos/subforge-fa?color=d4a359" alt="Release" /></a>
  <a href="https://github.com/POuRIos/subforge-fa/actions"><img src="https://img.shields.io/github/actions/workflow/status/POuRIos/subforge-fa/ci.yml?branch=main" alt="CI" /></a>
  <a href="https://pourios.github.io/subforge-fa/"><img src="https://img.shields.io/badge/playground-live-52b788" alt="ویراستار آنلاین" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-8d8579" alt="MIT License" /></a>
  <br />
  <a href="README.md">English</a> • <a href="README.fa.md">فارسی</a> • <a href="https://pourios.github.io/subforge-fa/">ویراستار آنلاین</a> • <a href="https://github.com/POuRIos/subforge-fa/discussions">گفتگو</a>
</p>

**SubForge FA** یک ابزار خط فرمان و اسکیل ایجنت هوش مصنوعی (برای Claude Code، Cursor و Antigravity) جهت ترجمه و ویراستاری زیرنویس فارسی است. ایده اصلی آن ساده است: زمان‌بندی، سینک صوتی، پاک‌سازی فرمت و بررسی کیفیت باید ۱۰۰٪ به کد قطعی سپرده شود تا مدل زبانی فقط روی کیفیت ترجمه و لحن طبیعی دیالوگ تمرکز کند.

مشکلات همیشگی ترجمه زیرنویس با هوش مصنوعی قابل پیش‌بینی هستند: ادغام یا جاافتادن خطوط در میانه فیلم، از بین رفتن سینک، تکرار `نگهبان:` و `مرد:` اول جملات، حذف شدن ترانه‌ها، اشتباه در مفرد/جمع فعل‌ها، حروف عربی `ي`/`ك` و برعکس شدن علامت تعجب و سؤال. SubForge FA این خطاها را قبل از تحویل فایل متوقف و اصلاح می‌کند.

---

## سه نسخه متناسب با ابزارهای شما

| قابلیت | [ساده (Sade)](editions/sade/README.fa.md) | [ویراست (Virast)](editions/virast/README.fa.md) | [پرده (Parde)](editions/parde/README.fa.md) |
| :--- | :---: | :---: | :---: |
| **کاربرد اصلی** | فایل‌های `.srt` از قبل همگام | کار کامل با زیرنویس (بدون نیاز به فیلم) | فیلم + صوت + زیرنویس |
| **پکیج‌های پایتون** | **هیچ** (فقط کتابخانه استاندارد) | `numpy`, `scipy`, `charset-normalizer` | سبک + اختیاری `openai-whisper` |
| **نیاز به FFmpeg؟** | خیر | خیر | بله |
| **انکدینگ `cp1256` / UTF-8 بدون BOM و BiDi RTL** | بله | بله | بله |
| **تشخیص مفرد/جمع از عربی و هاردساب `{\an8}`** | بله | بله (+ کالیبراسیون FFT و Trust Gate) | بله (+ کالیبراسیون FFT و Trust Gate) |
| **قفل واژه‌نامه `bible.json` و چانک‌های `<=60` خطی** | — | بله | بله |
| **نیم‌فاصله Virastar، شکست خط و خروجی `.vtt`/`.ass`** | — | بله | بله |
| **ممیزی کیفیت و کشف توهم (`DRIFT_CLUSTER`)** | ۶ گیت ساختاری | کامل ۱۴ گیت (۰ تا ۱۰۰) | کامل ۱۴ گیت (۰ تا ۱۰۰) |
| **تعمیر زیرنویس خراب (`repair`) و فصل سریال (`batch`)** | — | بله | بله |
| **سینک صوتی با فیلم (`vad` / `whisper`) و استخراج MKV** | — | — | بله |
| **فایل ریلیز (`v1.0.0`)** | `SubForge-FA-v1.0.0-Sade.zip` | `SubForge-FA-v1.0.0-Virast.zip` | `SubForge-FA-v1.0.0-Parde.zip` |

- **[ساده (Sade)](editions/sade/README.fa.md):** اگر فایل‌های زیرنویس از قبل با فیلم همگام هستند و نمی‌خواهید هیچ پکیجی نصب کنید.
- **[ویراست (Virast)](editions/virast/README.fa.md):** اگر فقط فایل‌های زیرنویس را دارید ولی ممیزی ۱۴ گیت، نرمال‌ساز Virastar، کالیبراسیون FFT و حالت سریال می‌خواهید (بدون نیاز به FFmpeg).
- **[پرده (Parde)](editions/parde/README.fa.md):** اگر فایل فیلم (`.mkv`/`.mp4`) دارید و می‌خواهید سینک زیرنویس با صدای واقعی فیلم قفل شود یا ترک‌های MKV را استخراج کنید.

---

## دموی اجرا

<p align="center">
  <img src="assets/demo.gif" alt="دموی اجرای SubForge FA" width="88%" />
</p>

---

## مقایسه واقعی روی فیلم آزاد Sintel (`CC-BY 3.0`)

سنجش با موتور `subforge verify` روی [بنچمارک Sintel](showcase/README.fa.md): خروجی بدون ابزار نمره **1.0 / 100** (۷ خطای مسدودکننده و ۳ هشدار) و خروجی SubForge FA نمره **100.0 / 100** (۰ خطا) می‌گیرد.

<p align="center">
  <img src="assets/before-after.png" alt="مقایسه واقعی خروجی زیرنویس" width="96%" />
</p>

---

## نصب سریع

**ویندوز (PowerShell — نصب نسخه Virast روی Antigravity؛ قابل تغییر با `-Edition sade|virast|parde`):**
```powershell
irm https://raw.githubusercontent.com/POuRIos/subforge-fa/main/scripts/install.ps1 | iex
```

**مک و لینوکس:**
```bash
curl -fsSL https://raw.githubusercontent.com/POuRIos/subforge-fa/main/scripts/install.sh | bash
```

**نصب روی Claude Code / Cursor / Antigravity (`skills.sh`):**
```bash
npx skills add POuRIos/subforge-fa
```

**نصب پکیج خط فرمان (`subforge`):**
```bash
git clone https://github.com/POuRIos/subforge-fa.git
cd subforge-fa
pip install -e .
subforge --version
```

---

## مستندات تکمیلی
- **راهنمای نسخه‌ها:** [ساده (Sade)](editions/sade/README.fa.md) • [ویراست (Virast)](editions/virast/README.fa.md) • [پرده (Parde)](editions/parde/README.fa.md)
- **معماری و ممیزی:** [Architecture](docs/architecture.md) • [14-Gate QA](docs/qa-gates.md) • [مرجع دستورات](docs/cli-reference.fa.md) ([English](docs/cli-reference.md))
- **کتابچه بومی‌سازی:** [Localization Playbook](skills/persian-subtitle-translator/references/localization-playbook.md)
- [CHANGELOG](CHANGELOG.md) • [مشارکت](CONTRIBUTING.md) • [مجوز MIT](LICENSE)

</div>
