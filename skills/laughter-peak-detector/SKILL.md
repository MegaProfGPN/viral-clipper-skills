---
name: laughter-peak-detector
description: >-
  Detect and segment human laughter timestamps from noisy gaming podcast, livestream, or reaction video audio locally with zero API keys using jrgillick/laughter-detection (MIT). Use to locate funny moments and reaction peaks before cutting vertical shorts.
---

# Laughter Peak Detector (MIT Wrapper)

Lightweight workspace wrapper for **[jrgillick/laughter-detection](https://github.com/jrgillick/laughter-detection)** (verified **MIT** license, Interspeech 2021 *"Robust Laughter Detection in Noisy Environments"*, ~299 stars, official author repo, zero paid API keys).

- **Pinned upstream commit:** `5d5e0327916959d832d95ffbef5f484efc93d799` (`master`)
- **Upstream LICENSE:** MIT (Copyright (c) 2018 jrgillick)
- **Why this repo instead of `omine-me/LaughterSegmentation`?** `omine-me/LaughterSegmentation` has MIT code, **but its HuggingFace model weights (`model.safetensors`) are restricted to research use only**. `jrgillick/laughter-detection` includes Switchboard-trained checkpoints directly inside the MIT repository.

## On-Demand Install (Separate Python Venv Recommended)

Upstream README notes it was originally tested on older Python/PyTorch/Librosa versions (Python 3.6, Librosa 0.8.1, PyTorch 1.3.1), so isolate it in its own virtual environment instead of modifying the workspace `.venv`:

```powershell
git clone https://github.com/jrgillick/laughter-detection.git engines/laughter-detection
Set-Location engines/laughter-detection
git checkout 5d5e0327916959d832d95ffbef5f484efc93d799
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

*(If modern Python/PyTorch raises deprecated `librosa` or `scipy` errors, pin compatible versions inside that isolated venv.)*

## Workflow

### 1. Extract clean mono WAV audio first (fast on Windows)
```powershell
ffmpeg -i input.mp4 -vn -ac 1 -ar 16000 audio_16k.wav
```

### 2. Detect laughter segments
```powershell
.\.venv\Scripts\python.exe segment_laughter.py `
  --input_audio_file=audio_16k.wav `
  --output_dir=./laughs_out `
  --save_to_textgrid=False `
  --save_to_audio_files=True `
  --min_length=0.2 `
  --threshold=0.5
```

- `--threshold` (`0.0` to `1.0`, default `0.5`): lower catches subtle chuckles (more false positives); raise to `0.65-0.75` for loud burst laughs in noisy gaming streams.
- `--min_length` (seconds, default `0.2`): raise to `0.5-1.0` to prioritize big group laughs over short breaths.
- Outputs `(start, end)` timestamp tuples printed to stdout, optional WAV clips, or Praat `.TextGrid` files.

### 3. Pad timestamps into short-form clip candidates
Take each `(start, end)` laugh peak and cut `[start - 15s, end + 5s]` so the clip captures the joke/gameplay setup plus the laugh payoff. Combine with **`chat-spike-finder`** for dual-signal ranking on VODs, or pass straight into **`reaction-video-composer`** / `ffmpeg-skill`.
