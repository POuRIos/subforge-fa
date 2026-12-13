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

## انتخاب نسخه متناسب با نیاز شما (۳ مدل مجزا)

پروژه **SubForge FA** در قالب **۳ نسخه مستقل و شخصی‌سازی‌شده** منتشر شده تا هر کاربر دقیقاً متناسب با امکانات سیستم و نیازش انتخاب کند:

| ویژگی / پیش‌نیاز | 🟢 [نسخه ۱: لایت (Lite)](editions/lite/README.fa.md) | 🔵 [نسخه ۲: استاندارد (Standard)](editions/standard/README.fa.md) | 🟣 [نسخه ۳: آلتیمیت (Ultimate)](editions/ultimate/README.fa.md) |
| :--- | :---: | :---: | :---: |
| **کاربرد اصلی** | ترجمه سریع فقط با EN + AR (+ FR) | موتور استودیویی زیرنویس (بدون نیاز به فیلم) | استودیو کامل سینما (ویدیو + صوت + زیرنویس) |
| **پکیج‌های خارجی پایتون** | **هیچ (صفر)** — فقط پایتون خام ۳.۱۰+ | سبک (`numpy`, `scipy`, `charset-normalizer`) | سبک + اختیاری `openai-whisper` |
| **نیاز به FFmpeg یا فایل ویدیو؟** | **ندارد** | **ندارد** | **دارد** (برای سینک صوتی با فیلم) |
| **انکدینگ (`cp1256`/UTF-8/بدون BOM) و BiDi RTL** | ✅ | ✅ | ✅ |
| **ابهام‌زدایی عربی و هاردساب فرانسوی (`{\an8}`)** | ✅ | ✅ (+ کالیبراسیون FFT و Trust Gate) | ✅ (+ کالیبراسیون FFT و Trust Gate) |
| **قفل واژه‌نامه `bible.json` و میکروچانک ۶۰ خطی** | — | ✅ | ✅ |
| **اعتبارسنجی لحظه‌ای `<50ms` چانک (`validate-chunk`)** | — | ✅ | ✅ |
| **ویراستار Virastar، شکست خط و خروجی `.vtt`/`.ass`** | — | ✅ | ✅ |
| **ممیزی کیفیت و کشف توهم (`DRIFT_CLUSTER`)** | ۶ گیت سریع | ✅ کامل ۱۴ گیت + نمره ۰ تا ۱۰۰ | ✅ کامل ۱۴ گیت + نمره ۰ تا ۱۰۰ |
| **پزشک تعمیر زیرنویس (`repair`) و حالت سریال (`batch`)** | — | ✅ | ✅ |
| **سینک صوتی با ویدیو (`vad` / `whisper` + کشف محل برش)** | — | — | ✅ |
| **بررسی و استخراج زیرنویس از فایل MKV/MP4** | — | — | ✅ |
| **فایل دانلودی در ریلیز `v1.0.0`** | `subforge-fa-v1.0.0-lite.zip` | `subforge-fa-v1.0.0-standard.zip` | `subforge-fa-v1.0.0-ultimate.zip` |

### کدام نسخه را انتخاب کنم؟
- **🟢 [لایت (Lite)](editions/lite/README.fa.md):** اگر فایل‌های انگلیسی و عربی شما از قبل با فیلم همگام هستند و می‌خواهید بدون نصب **حتی یک پکیج** در ۱۰ ثانیه ترجمه را شروع کنید.
- **🔵 [استاندارد (Standard)](editions/standard/README.fa.md)** *(پیشنهادی برای ۸۰٪ کاربران)*: اگر فقط فایل‌های زیرنویس را دارید ولی کیفیت واقعی **۱۰ از ۱۰** می‌خواهید (گیت ۱۴گانه ضدتوهم، ویراستار Virastar، کالیبراسیون FFT، پزشک زیرنویس و حالت فصل سریال) — بدون دردسر نصب FFmpeg و Whisper.
- **🟣 [آلتیمیت (Ultimate)](editions/ultimate/README.fa.md):** اگر فایل ویدیو (`.mkv`/`.mp4`) هم دارید و می‌خواهید قبل از ترجمه، سینک زیرنویس با صدای واقعی فیلم (شامل کشف اختلاف فریم‌ریت و اختلاف نسخه Theatrical/Unrated) قفل شود.

---

## نصب سریع نسخه دلخواه

۱. فایل `.zip` یا `.skill` نسخه انتخابی خود (**Lite**، **Standard** یا **Ultimate**) را از صفحه [Releases گیت‌هاب](https://github.com/POuRIos/subforge-fa/releases) دانلود کنید.
۲. پوشه داخل فایل را در مسیر اسکیل‌های ایجنت خود قرار دهید:
   - **Antigravity:** `~/.gemini/config/skills/<edition-folder>`
   - **Claude Code:** `~/.claude/skills/<edition-folder>`
   - **Cursor / پروژه:** `.cursor/skills/<edition-folder>` یا `.agents/skills/<edition-folder>`
۳. پیش‌نیازهای همان نسخه را نصب کنید:
   - **Lite:** هیچ پیش‌نیازی ندارد!
   - **Standard:** `pip install -r requirements.txt`
   - **Ultimate:** `pip install -r requirements.txt` (+ اختیاری `pip install -r requirements-whisper.txt`) + نصب FFmpeg

برای نصب کامل پکیج خط فرمان `subforge`:
```bash
git clone https://github.com/POuRIos/subforge-fa.git
cd subforge-fa
pip install -e .
subforge --version
```

---

## مستندات اختصاصی و تکمیلی
- **راهنمای اختصاصی هر ۳ نسخه:** [🟢 راهنمای Lite](editions/lite/README.fa.md) • [🔵 راهنمای Standard](editions/standard/README.fa.md) • [🟣 راهنمای Ultimate](editions/ultimate/README.fa.md)
- **معماری و گیت‌های کنترل کیفیت:** [Architecture](docs/architecture.md) • [14-Gate QA](docs/qa-gates.md)
- **راهنمای دستورات CLI:** [فارسی](docs/cli-reference.fa.md) | [English](docs/cli-reference.md)
- **کتابچه بومی‌سازی زیرنویس فارسی:** [Localization Playbook](skills/persian-subtitle-translator/references/localization-playbook.md)
- [تغییرات نسخه (CHANGELOG)](CHANGELOG.md) • [مشارکت (CONTRIBUTING)](CONTRIBUTING.md)

## مجوز انتشار
منتشر شده تحت مجوز [MIT License](LICENSE).

</div>
