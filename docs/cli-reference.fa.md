<div dir="rtl" align="right">

# راهنمای کامل دستورات خط فرمان (`subforge`)

```text
subforge <command> [options]
```

| دستور | کاربرد | پارامترهای کلیدی |
| :--- | :--- | :--- |
| `inspect <video>` | نمایش استریم‌های ویدیو، صوت و زیرنویس داخل MKV/MP4 | `--inspect-video <path>` |
| `extract-sub` | استخراج مستقیم زیرنویس از داخل MKV/MP4 | `--video <v> --sub-index <idx> --out <srt>` |
| `sync` | سنجش و تعمیر سینک زیرنویس با صدای ویدیو | `--video <v> --srt <srt> --mode auto\|vad\|whisper --lang en --apply --repair-piecewise --out <srt>` |
| `prepare` | ساخت ورک‌پک، کالیبراسیون FFT عربی/فرانسوی و میکروچانک‌ها | `--en <srt> [--ar <srt>] [--fr <srt>] [--en-sdh <srt>] [--bible <json>] --out <dir> --chunk-size 60` |
| `validate-chunk` | اعتبارسنجی لحظه‌ای یک چانک زیر ۵۰ میلی‌ثانیه | `--workpack <dir> --chunk <id_or_file> [--bible <json>]` |
| `status` | نمایش پیشرفت ترجمه و چانک بعدی | `--workpack <dir>` |
| `build` | مونتاژ نهایی ۱ به ۱ و خروجی `.srt` / `.vtt` / `.ass` | `--workpack <dir> [--out <path>] [--format srt\|vtt\|ass] [--comfort-timing] [--max-line-len 42]` |
| `verify` | ممیزی ۱۴ مرحله‌ای استودیو و امتیاز ۰ تا ۱۰۰ | `<target.fa.srt_or_dir> [--workpack <dir>] [--en <srt>] [--bible <json>] [--report <md>] [--json <json>] [--strict]` |
| `repair` | پزشک مستقل برای تعمیر زیرنویس‌های فارسی خراب | `--in <sub_in> [--out <sub_out>] [--shift-ms <int>] [--fps-from <f> --fps-to <f>] [--comfort-timing] [--format srt\|vtt\|ass]` |
| `batch` | مدیریت فصل کامل سریال (`prepare`, `status`, `verify`) | `subforge batch prepare\|status\|verify ...` |

</div>
