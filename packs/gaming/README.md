# 🎮 Gaming & Livestream VODs Pack (`packs/gaming`)

Twitch, YouTube Live, and Kick VOD clipping, facecam/gameplay split layouts, chat replay download & spike detection, OBS replay buffer automation, livestream production, and game trailers/design.

- **Primary skills:** 10
- **Companion skills (cross-listed):** 11
- **Recommended with:** [`core`](../core/README.md), [`reaction`](../reaction/README.md)
- **Install this pack only:** `.\skills\clipper\scripts\install.ps1 -Workspace $project -Pack gaming`

---

## Primary Skills

| Skill | Upstream Repo | Commit | License | Summary |
| :--- | :--- | :---: | :--- | :--- |
| [`ai-stream-clipper`](../../skills/ai-stream-clipper/SKILL.md) | [`arcticloud/ai-stream-clipper`](https://github.com/arcticloud/ai-stream-clipper) | `5d800b2` | MIT | Turn long Twitch, YouTube, or Kick gaming and reaction stream VODs (or local recordings) into vertical 1080x1920 clips… |
| [`chat-spike-finder`](../../skills/chat-spike-finder/SKILL.md) | [`xenova/chat-downloader`](https://github.com/xenova/chat-downloader) | `94ed3fe` | MIT | Download YouTube Live, Twitch, or Zoom chat replays with zero authentication using xenova/chat-downloader (MIT) and det… |
| [`game-designer`](../../skills/game-designer/SKILL.md) | [`dylantarre/animation-principles`](https://github.com/dylantarre/animation-principles) | `8359713` | MIT | Use when designing game feel, player feedback systems, or when creating animations that enhance gameplay and player sat… |
| [`game-development`](../../skills/game-development/SKILL.md) | [`dylantarre/animation-principles`](https://github.com/dylantarre/animation-principles) | `8359713` | MIT | Use when implementing game animations, player feedback, character movement, or interactive entertainment in Unity, Unre… |
| [`game-trailer-production`](../../skills/game-trailer-production/SKILL.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | `8c85352` | MIT | Provider-independent production workflow for AI agents creating game trailers and promos, including announcement, gamep… |
| [`gaming-entertainment`](../../skills/gaming-entertainment/SKILL.md) | [`dylantarre/animation-principles`](https://github.com/dylantarre/animation-principles) | `8359713` | MIT | Use when designing animations for gaming apps, streaming platforms, entertainment portals, or interactive media |
| [`livestream-event-production`](../../skills/livestream-event-production/SKILL.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | `8c85352` | MIT | Use this skill to plan, direct, troubleshoot, and hand off provider-independent live or hybrid livestream event product… |
| [`obs-replay-control`](../../skills/obs-replay-control/SKILL.md) | [`Elektordi/obs-websocket-py`](https://github.com/Elektordi/obs-websocket-py) | `5099bbd` | MIT | Automate OBS Studio locally via WebSocket v5 using Elektordi/obs-websocket-py (MIT) to save Replay Buffer clips, switch… |
| [`opensource-clipping`](../../skills/opensource-clipping/SKILL.md) | [`NaufalRizqullah/opensource-clipping`](https://github.com/NaufalRizqullah/opensource-clipping) | `d85b7f3` | MIT | Auto-clipper supporting Gaming Mode (--layout gaming-split with webcam-over-gameplay), YouTube replay heatmap weighting… |
| [`twitch-downloader`](../../skills/twitch-downloader/SKILL.md) | [`lay295/TwitchDownloader`](https://github.com/lay295/TwitchDownloader) | `1c89b32` | MIT | Download Twitch VODs, clips, and chat logs (JSON/HTML/TXT with BTTV, FFZ, and 7TV emotes) and render transparent or mas… |

## Companion Skills (Cross-Listed from Other Packs)

These skills live under another primary pack but are automatically included when installing with `-Pack gaming`.

| Skill | Primary Pack | Upstream Repo | License | Summary |
| :--- | :--- | :--- | :--- | :--- |
| [`laughter-peak-detector`](../../skills/laughter-peak-detector/SKILL.md) | [`reaction`](../reaction/README.md) | [`jrgillick/laughter-detection`](https://github.com/jrgillick/laughter-detection) | MIT | Detect and segment human laughter timestamps from noisy gaming podcast, livestream, or reaction video audio locally wit… |
| [`reaction-video-composer`](../../skills/reaction-video-composer/SKILL.md) | [`reaction`](../reaction/README.md) | [`Zulko/moviepy`](https://github.com/Zulko/moviepy) | MIT | Compose dual-source reaction videos locally on Windows using native FFmpeg filtergraphs or the official MIT library Zul… |
| [`faster-whisper`](../../skills/faster-whisper/SKILL.md) | [`core`](../core/README.md) | [`ThePlasmak/faster-whisper`](https://github.com/ThePlasmak/faster-whisper) | MIT | Local speech-to-text using faster-whisper. 4-6x faster than OpenAI Whisper with identical accuracy; GPU acceleration en… |
| [`youtube-clipper`](../../skills/youtube-clipper/SKILL.md) | [`core`](../core/README.md) | [`op7418/Youtube-clipper-skill`](https://github.com/op7418/Youtube-clipper-skill) | MIT | YouTube 视频智能剪辑工具。下载视频和字幕，AI 分析生成精细章节（几分钟级别）， 用户选择片段后自动剪辑、翻译字幕为中英双语、烧录字幕到视频，并生成总结文案。 使用场景：当用户需要剪辑 YouTube 视频、生成短视频片段、制作双… |
| [`video-to-shorts`](../../skills/video-to-shorts/SKILL.md) | [`core`](../core/README.md) | [`WhiteTowerAI/cut-as-code`](https://github.com/WhiteTowerAI/cut-as-code) | MIT | Use when a Project Protocol video needs short-form candidate planning, approval, horizontal extraction, or reviewed 9:1… |
| [`video-add-captions`](../../skills/video-add-captions/SKILL.md) | [`core`](../core/README.md) | [`WhiteTowerAI/cut-as-code`](https://github.com/WhiteTowerAI/cut-as-code) | MIT | Add word-timed captions to an Open Recut program. Use this skill to map the canonical transcript through timeline.json,… |
| [`audio-mixing-mastering`](../../skills/audio-mixing-mastering/SKILL.md) | [`core`](../core/README.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | MIT | Provider-independent audio mixing and mastering direction for AI agents finishing generated videos, ads, trailers, expl… |
| [`openverse-sfx`](../../skills/openverse-sfx/SKILL.md) | [`core`](../core/README.md) | [`Varnan-Tech/opendirectory`](https://github.com/Varnan-Tech/opendirectory) | MIT | Add a licensed soundtrack to any video for $0 with beat-matched music, Openverse sound effects, -16 LUFS mastering, and… |
| [`soundtrack`](../../skills/soundtrack/SKILL.md) | [`core`](../core/README.md) | [`iart-ai/javascript-animation-skills`](https://github.com/iart-ai/javascript-animation-skills) | MIT | This skill should be used when the user asks to "add music to the animation", "make the music in code", "synthesize a s… |
| [`shorts`](../../skills/shorts/SKILL.md) | [`core`](../core/README.md) | [`AgriciDaniel/claude-shorts`](https://github.com/AgriciDaniel/claude-shorts) | MIT | Interactive longform-to-shortform video creator. Extracts viral-ready short clips from long videos using Claude as the… |
| [`video-understand`](../../skills/video-understand/SKILL.md) | [`core`](../core/README.md) | [`WhiteTowerAI/cut-as-code`](https://github.com/WhiteTowerAI/cut-as-code) | MIT | Use when a video project needs reusable media metadata, word-level transcription, objective speech analysis, or evidenc… |

---

← Back to [All Packs](../README.md) · [Main README](../../README.md) · [Architecture](../../docs/ARCHITECTURE.md) · [Credits & Licenses](../../docs/CREDITS.md)
