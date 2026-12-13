# CLI Reference (`subforge`)

```text
subforge <command> [options]
```

| Command | Description | Key Flags |
| :--- | :--- | :--- |
| `inspect <video>` | Inspect MKV/MP4 video, audio, and embedded subtitle streams | `--inspect-video <path>` |
| `extract-sub` | Extract embedded subtitle stream from MKV/MP4 | `--video <v> --sub-index <idx> --out <srt>` |
| `sync` | Check/repair EN SRT sync against video audio | `--video <v> --srt <srt> --mode auto\|vad\|whisper --lang en --apply --repair-piecewise --out <srt> --report <json>` |
| `prepare` | Build zero-drop workpack + FFT AR/FR sync + micro-chunks | `--en <srt> [--ar <srt>] [--fr <srt>] [--en-sdh <srt>] [--bible <json>] --out <dir> --chunk-size 60` |
| `validate-chunk` | Validate one translated chunk in `<50ms` | `--workpack <dir> --chunk <id_or_file> [--bible <json>]` |
| `status` | Show workpack translation progress & next chunk | `--workpack <dir>` |
| `build` | Assemble 1-to-1 Persian subtitle | `--workpack <dir> [--out <path>] [--format srt\|vtt\|ass] [--comfort-timing] [--max-line-len 42] [--no-wrap]` |
| `verify` | Run 14-Gate Studio QA + 0–100 score | `<target.fa.srt_or_dir> [--workpack <dir>] [--en <srt>] [--bible <json>] [--report <md>] [--json <json>] [--strict]` |
| `repair` | Standalone Subtitle Doctor for messy Persian subs | `--in <sub_in> [--out <sub_out>] [--shift-ms <int>] [--fps-from <f> --fps-to <f>] [--comfort-timing] [--format srt\|vtt\|ass]` |
| `batch` | TV Season orchestrator (`prepare`, `status`, `verify`) | `subforge batch prepare\|status\|verify ...` |
