# 🎙️ Podcast & Multi-Speaker Pack (`packs/podcast`)

Podcast production, talking-head recuts, active-speaker 9:16 reframing, transcription/ASR providers, stem separation, noise cleanup, ADR/dialogue editing, dubbing, and accessible captions.

- **Primary skills:** 18
- **Companion skills (cross-listed):** 12
- **Recommended with:** [`core`](../core/README.md), [`growth-youtube`](../growth-youtube/README.md)
- **Install this pack only:** `.\skills\clipper\scripts\install.ps1 -Workspace $project -Pack podcast`

---

## Primary Skills

| Skill | Upstream Repo | Commit | License | Summary |
| :--- | :--- | :---: | :--- | :--- |
| [`amazon-transcribe`](../../skills/amazon-transcribe/SKILL.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | `8c85352` | MIT | Use Amazon Transcribe for AWS-based speech-to-text production: batch S3 transcription, real-time streaming, captions/su… |
| [`assemblyai-transcription`](../../skills/assemblyai-transcription/SKILL.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | `8c85352` | MIT | Use this skill when an agent needs AssemblyAI for speech-to-text or speech-understanding work in media production, incl… |
| [`audiobook-production`](../../skills/audiobook-production/SKILL.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | `8c85352` | MIT | Produce full-length audiobooks and long-form narration with generative voice tools. Use when the task is to turn a manu… |
| [`audioshake-stem-separation`](../../skills/audioshake-stem-separation/SKILL.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | `8c85352` | MIT | Operate AudioShake's cloud source-separation service (developer.audioshake.ai) to split a recording into stems. Use whe… |
| [`azure-speech`](../../skills/azure-speech/SKILL.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | `8c85352` | MIT | Use Microsoft Azure Speech in Foundry Tools for media-production speech workflows: speech-to-text, fast and batch trans… |
| [`captions-media-accessibility`](../../skills/captions-media-accessibility/SKILL.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | `8c85352` | MIT | Provider-independent captions and media accessibility direction for AI agents producing or finishing generated videos,… |
| [`clipsai`](../../skills/clipsai/SKILL.md) | [`ClipsAI/clipsai`](https://github.com/ClipsAI/clipsai) | — | MIT | Open-source Python library (ClipsAI/clipsai) for automatic topic-segmented video clipping (TextTiling + BERT embeddings… |
| [`deepgram-speech`](../../skills/deepgram-speech/SKILL.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | `8c85352` | MIT | Use for Deepgram speech and voice production workflows: speech-to-text transcription, live captions, diarization, audio… |
| [`dialogue-editing-adr`](../../skills/dialogue-editing-adr/SKILL.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | `8c85352` | MIT | Provider-independent dialogue editing and ADR direction for AI agents producing generated videos, films, ads, avatar cl… |
| [`elevenlabs-dubbing-voice-conversion`](../../skills/elevenlabs-dubbing-voice-conversion/SKILL.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | `8c85352` | MIT | Use for ElevenLabs provider-specific dubbing, localization, voice changer, speech-to-speech, and voice isolation/enhanc… |
| [`elevenlabs-scribe`](../../skills/elevenlabs-scribe/SKILL.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | `8c85352` | MIT | Use ElevenLabs Scribe for speech-to-text production workflows: transcribing audio or video files, diarization and speak… |
| [`google-cloud-speech`](../../skills/google-cloud-speech/SKILL.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | `8c85352` | MIT | Use this skill when a media-production agent needs Google Cloud speech and voice services for transcription, captions/s… |
| [`localization-dubbing-production`](../../skills/localization-dubbing-production/SKILL.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | `8c85352` | MIT | Provider-independent localization and dubbing production direction for AI agents producing translated videos, dubbed ad… |
| [`nvidia-maxine-audio-effects`](../../skills/nvidia-maxine-audio-effects/SKILL.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | `8c85352` | MIT | Use NVIDIA Maxine / NVIDIA AI for Media audio effects for speech cleanup and enhancement in live or offline media pipel… |
| [`nvidia-speech-nim`](../../skills/nvidia-speech-nim/SKILL.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | `8c85352` | MIT | Use NVIDIA Speech NIM microservices for speech production and voice workflows, including self-hosted ASR/STT, TTS, text… |
| [`podcast-production`](../../skills/podcast-production/SKILL.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | `8c85352` | MIT | Produce audio-first podcast episodes with generative tools — design the show and episode format (interview, narrative,… |
| [`talking-head-b-roll`](../../skills/talking-head-b-roll/SKILL.md) | [`iart-ai/motion-skills`](https://github.com/iart-ai/motion-skills) | `eaa7341` | MIT | Add b-roll motion graphics to a talking-head video. Transcribes the recording with word timings, decides line by line w… |
| [`talking-head-podcast-recut`](../../skills/talking-head-podcast-recut/SKILL.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | `8c85352` | MIT | Provider-independent production workflow for recutting long talking-head, podcast, interview, webinar, panel, lecture,… |

## Companion Skills (Cross-Listed from Other Packs)

These skills live under another primary pack but are automatically included when installing with `-Pack podcast`.

| Skill | Primary Pack | Upstream Repo | License | Summary |
| :--- | :--- | :--- | :--- | :--- |
| [`opensource-clipping`](../../skills/opensource-clipping/SKILL.md) | [`gaming`](../gaming/README.md) | [`NaufalRizqullah/opensource-clipping`](https://github.com/NaufalRizqullah/opensource-clipping) | MIT | Auto-clipper supporting Gaming Mode (--layout gaming-split with webcam-over-gameplay), YouTube replay heatmap weighting… |
| [`laughter-peak-detector`](../../skills/laughter-peak-detector/SKILL.md) | [`reaction`](../reaction/README.md) | [`jrgillick/laughter-detection`](https://github.com/jrgillick/laughter-detection) | MIT | Detect and segment human laughter timestamps from noisy gaming podcast, livestream, or reaction video audio locally wit… |
| [`faster-whisper`](../../skills/faster-whisper/SKILL.md) | [`core`](../core/README.md) | [`ThePlasmak/faster-whisper`](https://github.com/ThePlasmak/faster-whisper) | MIT | Local speech-to-text using faster-whisper. 4-6x faster than OpenAI Whisper with identical accuracy; GPU acceleration en… |
| [`audio-mixing-mastering`](../../skills/audio-mixing-mastering/SKILL.md) | [`core`](../core/README.md) | [`calesthio/generative-media-skills`](https://github.com/calesthio/generative-media-skills) | MIT | Provider-independent audio mixing and mastering direction for AI agents finishing generated videos, ads, trailers, expl… |
| [`video-add-captions`](../../skills/video-add-captions/SKILL.md) | [`core`](../core/README.md) | [`WhiteTowerAI/cut-as-code`](https://github.com/WhiteTowerAI/cut-as-code) | MIT | Add word-timed captions to an Open Recut program. Use this skill to map the canonical transcript through timeline.json,… |
| [`video-to-shorts`](../../skills/video-to-shorts/SKILL.md) | [`core`](../core/README.md) | [`WhiteTowerAI/cut-as-code`](https://github.com/WhiteTowerAI/cut-as-code) | MIT | Use when a Project Protocol video needs short-form candidate planning, approval, horizontal extraction, or reviewed 9:1… |
| [`video-add-b-roll`](../../skills/video-add-b-roll/SKILL.md) | [`core`](../core/README.md) | [`WhiteTowerAI/cut-as-code`](https://github.com/WhiteTowerAI/cut-as-code) | MIT | Use when a talking-head, interview, documentary, or explanatory video needs deliberate transcript-timed visual cutaways… |
| [`find-broll`](../../skills/find-broll/SKILL.md) | [`core`](../core/README.md) | [`louisedesadeleer/b-roll-finder`](https://github.com/louisedesadeleer/b-roll-finder) | MIT | Source b-roll for a video edit — classify each moment, scope the search, return vetted candidates, place on the word. U… |
| [`cut-video`](../../skills/cut-video/SKILL.md) | [`core`](../core/README.md) | [`louisedesadeleer/cut-video`](https://github.com/louisedesadeleer/cut-video) | MIT | Tighten a long recording aggressively — remove silences, fillers, hedges, false starts, and repetitions while preservin… |
| [`openverse-sfx`](../../skills/openverse-sfx/SKILL.md) | [`core`](../core/README.md) | [`Varnan-Tech/opendirectory`](https://github.com/Varnan-Tech/opendirectory) | MIT | Add a licensed soundtrack to any video for $0 with beat-matched music, Openverse sound effects, -16 LUFS mastering, and… |
| [`soundtrack`](../../skills/soundtrack/SKILL.md) | [`core`](../core/README.md) | [`iart-ai/javascript-animation-skills`](https://github.com/iart-ai/javascript-animation-skills) | MIT | This skill should be used when the user asks to "add music to the animation", "make the music in code", "synthesize a s… |
| [`video-understand`](../../skills/video-understand/SKILL.md) | [`core`](../core/README.md) | [`WhiteTowerAI/cut-as-code`](https://github.com/WhiteTowerAI/cut-as-code) | MIT | Use when a video project needs reusable media metadata, word-level transcription, objective speech analysis, or evidenc… |

---

← Back to [All Packs](../README.md) · [Main README](../../README.md) · [Architecture](../../docs/ARCHITECTURE.md) · [Credits & Licenses](../../docs/CREDITS.md)
