---
name: color-grading
description: Deterministic color grading and correction execution skill for video pipelines. Safely applies caller-specified operations—HDR (PQ/HLG, BT.2020) to SDR BT.709 tone mapping, 3D .cube LUTs, lossless color tag rewrites, Dolby Vision RPU removal, primary corrections (exposure, contrast, saturation, white balance, gamma, lift/gain, levels, curves), broadcast legalization (BT.709/EBU R 103), camera matching, and ACES/OCIO transforms—with validated outputs and provenance. Does not choose creative looks, analyze media, edit timelines, or run arbitrary ffmpeg filters.
---

# color-grading

Machine interface: `color-grading run - --json` with a `color-grading/request@1` document on stdin; exactly one
`color-grading/response@1` document on stdout. `skill --json` prints the contract, `doctor --json` the environment,
`plan - --json` a dry run, `validate - --json` a schema check.

Rules for a calling agent:
1. Decide first (video-production-agent): which operation, which LUT, which tonemap curve, which retag target.
   This skill has no defaults for creative parameters that matter (LUT path, retag target) and never guesses which
   colour treatment to apply.
2. Give explicit, typed parameters: `HDR_TO_SDR` needs nothing but has typed `tonemap`/`peak_nits`/`desat`/`force`
   (without `tonemap` the curve follows the input's transfer: `mobius` for HLG, `hable` for PQ and anything else, ADR-28);
   `LUT_APPLY` needs `lut_path`; `RETAG` needs `target`; `PRIMARY_CORRECTION` needs nothing but has typed
   `exposure`/`contrast`/`saturation`/`temperature`/`tint`/`gamma`/`lift`/`gain`/`levels_in_black`/
   `levels_in_white`/`levels_out_black`/`levels_out_white`/`curves`, each independently optional and defaulting to
   unchanged (`curves` defaults to no preset); `OCIO_TRANSFORM` needs `source_space` and either `destination_space`
   or `display` + `view` (names from the config), optional `config`/`look`/`lut_size`/`output_tags`; `MATCH_CAMERA`
   needs `reference_path` (camera A), with `at`/`reference_at`, `model`, optional `patches`, `lut_size`. Tone-mapping curve and correction values are always the caller's,
   never automatic.
3. Never send commands, argv, filter strings or executable paths: the request is rejected. A LUT path is data,
   resolved through its own path policy and hashed into provenance; it is never a filter string.
4. Keep outputs inside the workspace, never at the input path; set `overwrite: true` deliberately. An output's
   container must match the source's (this skill does not convert containers; that is ffmpeg-skill/export).
5. Read `results[].status`, `outputs[].provenance` and `error` from the JSON; the exit code is 0 only when `ok`
   is true.
6. An alpha source (ProRes 4444, qtrle, PNG) keeps its alpha through `LUT_APPLY` / `PRIMARY_CORRECTION` when ffmpeg-skill
   has `--keep-alpha`; other re-encoding operations refuse it (`alpha_not_preserved`). Say how its colour is stored with
   `project.source.alpha_mode: straight | premultiplied` (unsaid: PNG is straight, anything else is taken as straight
   with a warning). Premultiplied grading requires the installed color tool to declare `--source-alpha-mode`.
   Older engines return `alpha_premultiplied`. The contract's `alpha` block states that baseline refusal; where both
   capabilities in `alpha_extensions.premultiplied_grading.requires` are `supported` in `doctor`, that extension
   applies instead (ADR-33 addendum 1). `project.source.drop_alpha: true` asks for an opaque result instead (ADR-33).

See README.md for the schemas, operation table, error codes and limitations.
