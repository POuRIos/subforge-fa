<div dir="rtl" align="right">

<div align="center">

<img src="assets/hero-banner.png" alt="SubForge FA — استودیوی هوشمند زیرنویس فارسی" width="100%" />

[![تست آنلاین](https://img.shields.io/badge/Live_Playground-تست_آنلاین-0ea5e9?style=for-the-badge&logo=githubpages&logoColor=white)](https://pourios.github.io/subforge-fa/)
[![Release](https://img.shields.io/github/v/release/POuRIos/subforge-fa?style=for-the-badge&color=0284c7)](https://github.com/POuRIos/subforge-fa/releases)
[![CI](https://img.shields.io/github/actions/workflow/status/POuRIos/subforge-fa/ci.yml?branch=main&style=for-the-badge&label=CI)](https://github.com/POuRIos/subforge-fa/actions)
[![Discussions](https://img.shields.io/github/discussions/POuRIos/subforge-fa?style=for-the-badge&color=f59e0b)](https://github.com/POuRIos/subforge-fa/discussions)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-22c55e?style=for-the-badge)](LICENSE)

[🇬🇧 **English README**](README.md) | 🇮🇷 **فارسی** | [🌐 **سایت تعاملی و تست آنلاین**](https://pourios.github.io/subforge-fa/)

</div>

---

## دموی اجرای موتور

<div align="center">
  <img src="assets/demo.gif" alt="دموی اجرای SubForge FA" width="88%" />
</div>

---

## بنچمارک واقعی: پرامپت معمولی هوش مصنوعی در برابر SubForge FA

اندازه‌گیری‌شده با موتور واقعی `subforge verify` روی [بنچمارک فیلم آزاد Sintel (CC-BY 3.0)](showcase/README.fa.md): **خروجی معمولی نمره `1.0 / 100` (۷ خطای مسدودکننده)** و **خروجی SubForge FA نمره `100.0 / 100` (۰ خطا)** می‌گیرد.

<div align="center">
  <img src="assets/before-after.png" alt="مقایسه خروجی معمولی و SubForge FA" width="96%" />
</div>

---

## نصب سریع ۳۰ ثانیه‌ای (تک‌خطی)

**ویندوز (PowerShell — نصب خودکار نسخه Studio در Antigravity):**
```powershell
irm https://raw.githubusercontent.com/POuRIos/subforge-fa/main/scripts/install.ps1 | iex
```

**مک و لینوکس:**
```bash
curl -fsSL https://raw.githubusercontent.com/POuRIos/subforge-fa/main/scripts/install.sh | bash
```

**نصب مستقیم روی Claude Code / Cursor / Antigravity (`skills.sh`):**
```bash
npx skills add POuRIos/subforge-fa
```

---

## انتخاب نسخه متناسب با نیاز شما (۳ مدل مجزا)

پروژه **SubForge FA** در قالب **۳ نسخه مستقل و شخصی‌سازی‌شده** منتشر شده تا هر کاربر دقیقاً متناسب با امکانات سیستم و نیازش انتخاب کند:

| ویژگی / پیش‌نیاز | 🟢 [نسخه ۱: کلاسیک (Classic)](editions/classic/README.fa.md) | 🔵 [نسخه ۲: استودیو (Studio)](editions/studio/README.fa.md) | 🟣 [نسخه ۳: سینما (Cinema)](editions/cinema/README.fa.md) |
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
| **فایل دانلودی در ریلیز `v1.0.0`** | `SubForge-FA-v1.0.0-Classic.zip` | `SubForge-FA-v1.0.0-Studio.zip` | `SubForge-FA-v1.0.0-Cinema.zip` |

### کدام نسخه را انتخاب کنم؟
- **🟢 [کلاسیک (Classic)](editions/classic/README.fa.md):** اگر فایل‌های انگلیسی و عربی شما از قبل با فیلم همگام هستند و می‌خواهید بدون نصب **حتی یک پکیج** در ۱۰ ثانیه ترجمه را شروع کنید.
- **🔵 [استودیو (Studio)](editions/studio/README.fa.md)** *(پیشنهادی برای ۸۰٪ کاربران)*: اگر فقط فایل‌های زیرنویس را دارید ولی کیفیت واقعی **۱۰ از ۱۰** می‌خواهید (گیت ۱۴گانه ضدتوهم، ویراستار Virastar، کالیبراسیون FFT، پزشک زیرنویس و حالت فصل سریال) — بدون دردسر نصب FFmpeg و Whisper.
- **🟣 [سینما (Cinema)](editions/cinema/README.fa.md):** اگر فایل ویدیو (`.mkv`/`.mp4`) هم دارید و می‌خواهید قبل از ترجمه، سینک زیرنویس با صدای واقعی فیلم (شامل کشف اختلاف فریم‌ریت و اختلاف نسخه Theatrical/Unrated) قفل شود.

---

## نصب سریع نسخه دلخواه

۱. فایل `.zip` یا `.skill` نسخه انتخابی خود (**Classic**، **Studio** یا **Cinema**) را از صفحه [Releases گیت‌هاب](https://github.com/POuRIos/subforge-fa/releases) دانلود کنید.
۲. پوشه داخل فایل را در مسیر اسکیل‌های ایجنت خود قرار دهید:
   - **Antigravity:** `~/.gemini/config/skills/<edition-folder>`
   - **Claude Code:** `~/.claude/skills/<edition-folder>`
   - **Cursor / پروژه:** `.cursor/skills/<edition-folder>` یا `.agents/skills/<edition-folder>`
۳. پیش‌نیازهای همان نسخه را نصب کنید:
   - **Classic:** هیچ پیش‌نیازی ندارد!
   - **Studio:** `pip install -r requirements.txt`
   - **Cinema:** `pip install -r requirements.txt` (+ اختیاری `pip install -r requirements-whisper.txt`) + نصب FFmpeg

برای نصب کامل پکیج خط فرمان `subforge`:
```bash
git clone https://github.com/POuRIos/subforge-fa.git
cd subforge-fa
pip install -e .
subforge --version
```

---

## مستندات اختصاصی و تکمیلی
- **راهنمای اختصاصی هر ۳ نسخه:** [🟢 راهنمای Classic](editions/classic/README.fa.md) • [🔵 راهنمای Studio](editions/studio/README.fa.md) • [🟣 راهنمای Cinema](editions/cinema/README.fa.md)
- **معماری و گیت‌های کنترل کیفیت:** [Architecture](docs/architecture.md) • [14-Gate QA](docs/qa-gates.md)
- **راهنمای دستورات CLI:** [فارسی](docs/cli-reference.fa.md) | [English](docs/cli-reference.md)
- **کتابچه بومی‌سازی زیرنویس فارسی:** [Localization Playbook](skills/persian-subtitle-translator/references/localization-playbook.md)
- [تغییرات نسخه (CHANGELOG)](CHANGELOG.md) • [مشارکت (CONTRIBUTING)](CONTRIBUTING.md)

## مجوز انتشار
منتشر شده تحت مجوز [MIT License](LICENSE).

</div>
