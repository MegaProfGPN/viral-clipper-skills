# 😮 Reaction & Commentary Pack (`packs/reaction`)

Dual-source reaction compositing (PiP, 50/50 split, 35/65 stacked), audio offset sync, laughter peak detection, performance direction, and video understanding/reference analysis.

- **Primary skills:** 7
- **Companion skills (cross-listed):** 12
- **Recommended with:** [`core`](../core/README.md), [`gaming`](../gaming/README.md)
- **Install this pack only:** `.\skills\clipper\scripts\install.ps1 -Workspace $project -Pack reaction`

---

## Primary Skills

| Skill | Upstream Repo | Commit | License | Summary |
| :--- | :--- | :---: | :--- | :--- |
| [`laughter-peak-detector`](../../skills/laughter-peak-detector/SKILL.md) | [`jrgillick/laughter-detection`](https://github.com/jrgillick/laughter-detection) | `5d5e032` | MIT | Detect and segment human laughter timestamps from noisy gaming podcast, livestream, or reaction video audio locally wit… |
| [`performance-direction`](../../skills/performance-direction/SKILL.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | `8c85352` | MIT | Provider-independent performance direction for generated video, avatar/spokesperson clips, animation, ads, film scenes,… |
| [`precise-video-description`](../../skills/precise-video-description/SKILL.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | `8c85352` | MIT | Provider-independent production guidance for converting observed video into precise, objective, temporally ordered lang… |
| [`reaction-video-composer`](../../skills/reaction-video-composer/SKILL.md) | [`Zulko/moviepy`](https://github.com/Zulko/moviepy) | `211e4b1` | MIT | Compose dual-source reaction videos locally on Windows using native FFmpeg filtergraphs or the official MIT library Zul… |
| [`reference-media-analysis`](../../skills/reference-media-analysis/SKILL.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | `8c85352` | MIT | Provider-independent reference media analysis for generated-media production. Use when an agent must analyze reference… |
| [`twelvelabs-video-understanding`](../../skills/twelvelabs-video-understanding/SKILL.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | `8c85352` | MIT | Use when an agent must make TwelveLabs do real video-understanding work: indexing footage, semantic/visual search acros… |
| [`video-description-oversight`](../../skills/video-description-oversight/SKILL.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | `8c85352` | MIT | Provider-independent governance workflow for verifying and correcting human- or model-generated video descriptions. Use… |

## Companion Skills (Cross-Listed from Other Packs)

These skills live under another primary pack but are automatically included when installing with `-Pack reaction`.

| Skill | Primary Pack | Upstream Repo | License | Summary |
| :--- | :--- | :--- | :--- | :--- |
| [`ai-stream-clipper`](../../skills/ai-stream-clipper/SKILL.md) | [`gaming`](../gaming/README.md) | [`arcticloud/ai-stream-clipper`](https://github.com/arcticloud/ai-stream-clipper) | MIT | Turn long Twitch, YouTube, or Kick gaming and reaction stream VODs (or local recordings) into vertical 1080x1920 clips… |
| [`chat-spike-finder`](../../skills/chat-spike-finder/SKILL.md) | [`gaming`](../gaming/README.md) | [`xenova/chat-downloader`](https://github.com/xenova/chat-downloader) | MIT | Download YouTube Live, Twitch, or Zoom chat replays with zero authentication using xenova/chat-downloader (MIT) and det… |
| [`opensource-clipping`](../../skills/opensource-clipping/SKILL.md) | [`gaming`](../gaming/README.md) | [`NaufalRizqullah/opensource-clipping`](https://github.com/NaufalRizqullah/opensource-clipping) | MIT | Auto-clipper supporting Gaming Mode (--layout gaming-split with webcam-over-gameplay), YouTube replay heatmap weighting… |
| [`twitch-downloader`](../../skills/twitch-downloader/SKILL.md) | [`gaming`](../gaming/README.md) | [`lay295/TwitchDownloader`](https://github.com/lay295/TwitchDownloader) | MIT | Download Twitch VODs, clips, and chat logs (JSON/HTML/TXT with BTTV, FFZ, and 7TV emotes) and render transparent or mas… |
| [`obs-replay-control`](../../skills/obs-replay-control/SKILL.md) | [`gaming`](../gaming/README.md) | [`Elektordi/obs-websocket-py`](https://github.com/Elektordi/obs-websocket-py) | MIT | Automate OBS Studio locally via WebSocket v5 using Elektordi/obs-websocket-py (MIT) to save Replay Buffer clips, switch… |
| [`faster-whisper`](../../skills/faster-whisper/SKILL.md) | [`core`](../core/README.md) | [`ThePlasmak/faster-whisper`](https://github.com/ThePlasmak/faster-whisper) | MIT | Local speech-to-text using faster-whisper. 4-6x faster than OpenAI Whisper with identical accuracy; GPU acceleration en… |
| [`video-add-captions`](../../skills/video-add-captions/SKILL.md) | [`core`](../core/README.md) | [`WhiteTowerAI/cut-as-code`](https://github.com/WhiteTowerAI/cut-as-code) | MIT | Add word-timed captions to an Open Recut program. Use this skill to map the canonical transcript through timeline.json,… |
| [`video-to-shorts`](../../skills/video-to-shorts/SKILL.md) | [`core`](../core/README.md) | [`WhiteTowerAI/cut-as-code`](https://github.com/WhiteTowerAI/cut-as-code) | MIT | Use when a Project Protocol video needs short-form candidate planning, approval, horizontal extraction, or reviewed 9:1… |
| [`audio-mixing-mastering`](../../skills/audio-mixing-mastering/SKILL.md) | [`core`](../core/README.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | MIT | Provider-independent audio mixing and mastering direction for AI agents finishing generated videos, ads, trailers, expl… |
| [`openverse-sfx`](../../skills/openverse-sfx/SKILL.md) | [`core`](../core/README.md) | [`Varnan-Tech/opendirectory`](https://github.com/Varnan-Tech/opendirectory) | MIT | Add a licensed soundtrack to any video for $0 with beat-matched music, Openverse sound effects, -16 LUFS mastering, and… |
| [`soundtrack`](../../skills/soundtrack/SKILL.md) | [`core`](../core/README.md) | [`iart-ai/javascript-animation-skills`](https://github.com/iart-ai/javascript-animation-skills) | MIT | This skill should be used when the user asks to "add music to the animation", "make the music in code", "synthesize a s… |
| [`video-understand`](../../skills/video-understand/SKILL.md) | [`core`](../core/README.md) | [`WhiteTowerAI/cut-as-code`](https://github.com/WhiteTowerAI/cut-as-code) | MIT | Use when a video project needs reusable media metadata, word-level transcription, objective speech analysis, or evidenc… |

---

← Back to [All Packs](../README.md) · [Main README](../../README.md) · [Architecture](../../docs/ARCHITECTURE.md) · [Credits & Licenses](../../docs/CREDITS.md)
