---
name: clipsai
description: >-
  Open-source Python library (ClipsAI/clipsai) for automatic topic-segmented video clipping (TextTiling + BERT embeddings) and AI active-speaker 9:16 vertical reframing (WhisperX + Pyannote speaker diarization). Use when the user wants automated NLP topic-boundary clip discovery or multi-speaker active-speaker camera tracking/cropping on long-form podcasts, interviews, or speeches.
---

# ClipsAI (`engines/clipsai`)

Local clone path: `engines/clipsai/` (upstream: `https://github.com/ClipsAI/clipsai`).

## Core Capabilities

1. **Automated Topic Clipping (`ClipFinder`)**:
   - Transcribes audio via `Transcriber` (WhisperX word-level timestamps).
   - Uses TextTiling + BERT embeddings to detect semantic topic shifts and output coherent clip `start_time` / `end_time` ranges.
2. **Active-Speaker 9:16 Reframing (`resize`)**:
   - Uses Pyannote speaker diarization + face/speaker tracking to dynamically pan/crop 16:9 multi-speaker podcasts into 9:16 vertical video focused on whoever is speaking.

## Quick Usage Pattern (Python)

```python
from clipsai import ClipFinder, Transcriber, resize

transcriber = Transcriber()
transcription = transcriber.transcribe(audio_file_path="input.mp4")

clipfinder = ClipFinder()
clips = clipfinder.find_clips(transcription=transcription)

crops = resize(
    video_file_path="input.mp4",
    pyannote_auth_token="<HF_TOKEN>",
    aspect_ratio=(9, 16),
)
```

## Notes
- Requires a dedicated Python environment with `clipsai`, `whisperx`, and a Hugging Face token for `pyannote/speaker-diarization` when using `resize()`.
- For fast CPU-only single-speaker clipping on Windows without PyTorch/Pyannote overhead, prefer `viral-video-clipper-suite`'s built-in `faster-whisper` + `ffmpeg-skill` pipeline.
