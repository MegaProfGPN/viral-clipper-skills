# Curated Skill Guide by Production Stage

> **Single source of truth:** This guide groups selected skills by production stage for browsing. It is **not** an exhaustive inventory. For the complete, auto-generated list of every installed skill (including `/clipper` and the master suite), always use the **[Complete skill index](./skills-index.md)**.

## 1. Ingest, Auto-Clipper Engines & Talking-Head Cut

| Skill | Source Repo | Summary | Path |
| :--- | :--- | :--- | :--- |
| `chengfeng-check-updates` | `Agentchengfeng/chengfeng-videocut-skills` | 剪辑环境的唯一管理者：就绪检查（skills 是否最新 → Runtime 是否配套）、Skills 更新激活、Runtime 安装与体检。用户说检查更新、安装剪辑环境、装播放器、检查剪辑环境、剪辑环境就绪了吗、配置转录凭证时使用；业务 Skill（剪口播/字幕/画面/导出）第 0 步也引用本 Skill 的就绪检查。不用于剪辑、字幕、画面、导出本身或项目数 | [SKILL.md](../../chengfeng-check-updates/SKILL.md) |
| `chengfeng-cut` | `Agentchengfeng/chengfeng-videocut-skills` | 剪辑中文口播原素材：逐词转录、词典修字出修字表、五轮扫描找口误与重复、汇总表与重复句子表、打开 Studio 让用户复核、复盘沉淀用户偏好与词典。只产出一份已复核的删词账本，不切媒体、不做字幕、不做分镜动画。用户说剪口播、处理口误、生成口播基础素材、继续剪口播，或确认卡回传 action=return_cut_review 时使用。不要用于执行物理剪切、导出 | [SKILL.md](../../chengfeng-cut/SKILL.md) |
| `chengfeng-export` | `Agentchengfeng/chengfeng-videocut-skills` | 把剪好的口播烧成一个成片文件：账本切片段、推近、字幕、HTML 画面层，一次全部烧进 mp4。用户说导出、出成片、烧字幕、渲染、导出视频、生成最终文件时使用。不要用于生成删词候选、写字幕、做画面动画。 | [SKILL.md](../../chengfeng-export/SKILL.md) |
| `chengfeng-report-bug` | `Agentchengfeng/chengfeng-videocut-skills` | 整理、脱敏并上报 chengfeng-videocut 的 GitHub Bug。用户说上报 Bug、反馈剪口播问题、提交 GitHub Issue、这个问题告诉开发者，或要求继续提交已预览的 Bug 草稿时使用。不要用于功能建议、普通排错、代码提交或未获用户确认的自动上报。 | [SKILL.md](../../chengfeng-report-bug/SKILL.md) |
| `chengfeng-subtitle` | `Agentchengfeng/chengfeng-videocut-skills` | 给剪好的口播做字幕：直接用已有的逐词稿加账本算出剪后时间（不必导出、不必重新转录）、用词典和作者文稿改写听错的专名、按句子分屏、在 Studio 里逐屏复核。用户说做字幕、加字幕、改字幕、重新分屏、字幕不对时使用。不要用于删词剪辑、物理剪切、分镜动画或成片渲染。 | [SKILL.md](../../chengfeng-subtitle/SKILL.md) |
| `chengfeng-videocut-workbench` | `Agentchengfeng/chengfeng-videocut-skills` | 操作 chengfeng-videocut 剪辑工作台的已有工程，通过 Runtime CLI 查工程与词句位置、添加或替换画面覆盖层、移除画面、删除明确指定的词句或片段、拆分裁剪移动已有片段、调整画布比例并回读核验。用户说插入片段、删掉这句、移除动画、换个画面、调整顺序或管理时间线时使用；先区分画面覆盖与主轨顺延插入，不负责自动判断口误、创作动画、制作字幕 | [SKILL.md](../../chengfeng-videocut-workbench/SKILL.md) |
| `chengfeng-visual` | `Agentchengfeng/chengfeng-videocut-skills` | 给剪好的口播配画面：在录屏上盖 HTML 层（圈重点标注 / 小黑整屏动画 / 推近），层绑字幕屏、由播放器逐帧驱动、直接在预览里看。用户说做分镜、配画面、加动画、圈重点、B-roll、做 storyboard 时使用。不要用于删词剪辑、字幕、物理剪切或成片渲染。 | [SKILL.md](../../chengfeng-visual/SKILL.md) |
| `clipsai` | `ClipsAI/clipsai` | Open-source Python library (ClipsAI/clipsai) for automatic topic-segmented video clipping (TextTiling + BERT embeddings) and AI active-speaker 9:16 vertical reframing (WhisperX + P | [SKILL.md](../../clipsai/SKILL.md) |
| `cut-video` | `louisedesadeleer/cut-video` | Tightens long talking-head recordings using MFA word boundaries — removes silences, fillers, false starts, and repetitions while preserving laughs and comedic pauses. | [SKILL.md](../../cut-video/SKILL.md) |
| `moneyprinterturbo-video` | `harry0703/MoneyPrinterTurbo` | Use this skill whenever the user wants to create a finished video from a topic, title, idea, prompt, or script with MoneyPrinterTurbo. This includes short-form, voice-over, educati | [SKILL.md](../../moneyprinterturbo-video/SKILL.md) |
| `openchatcut` | `0xsline/OpenChatCut` | Connect an MCP-capable coding agent to OpenChatCut and edit local video projects. Use when the user asks to install, connect, or set up OpenChatCut; inspect or edit an OpenChatCut  | [SKILL.md](../../openchatcut/SKILL.md) |
| `openshorts` | `mutonby/openshorts` | Turn long videos (podcasts, webinars, streams) into vertical 9:16 clips with subtitles, re-cut them, and publish them to TikTok, Instagram, YouTube, Facebook, LinkedIn, Threads and | [SKILL.md](../../openshorts/SKILL.md) |
| `shorts` | `AgriciDaniel/claude-shorts` | Interactive longform-to-shortform video creator. Extracts viral-ready short clips from long videos using Claude as the orchestrator. Transcribes with faster-whisper (GPU), Claude s | [SKILL.md](../../shorts/SKILL.md) |
| `super-video-maker` | `Bomx/OpenVideo` | End-to-end AI video production skill for agentic frameworks. Use when the user asks to make, edit, repurpose, caption, soundtrack, or export videos using HeyGen avatars, Seedance o | [SKILL.md](../../super-video-maker/SKILL.md) |
| `video-editing` | `affaan-m/ECC` | AI-assisted video editing workflows for cutting, structuring, and augmenting real footage. Covers the full pipeline from raw capture through FFmpeg, Remotion, ElevenLabs, fal.ai, a | [SKILL.md](../../video-editing/SKILL.md) |
| `youtube-clipper` | `op7418/Youtube-clipper-skill` | YouTube 视频智能剪辑工具。下载视频和字幕，AI 分析生成精细章节（几分钟级别）， 用户选择片段后自动剪辑、翻译字幕为中英双语、烧录字幕到视频，并生成总结文案。 使用场景：当用户需要剪辑 YouTube 视频、生成短视频片段、制作双语字幕版本时。 关键词：视频剪辑、YouTube、字幕翻译、双语字幕、视频下载、clip video | [SKILL.md](../../youtube-clipper/SKILL.md) |
| `youtube-shorts-generator` | `Anil-matcha/AI-Youtube-Shorts-Generator` | Generate viral 9:16 YouTube Shorts (or TikTok/Reels clips) from a long-form YouTube URL or local video. Triggers on requests like "make shorts from this video", "extract viral clip | [SKILL.md](../../youtube-shorts-generator/SKILL.md) |

## 2. Local FFmpeg, Color Grading & NLE / CapCut

| Skill | Source Repo | Summary | Path |
| :--- | :--- | :--- | :--- |
| `capcut-edit` | `renezander030/capcut-cli` | Edit CapCut / JianYing video projects — read and write subtitles, timing, speed, volume, templates, animations (fade/ken-burns), and cut long-form to shorts. Use when the user ment | [SKILL.md](../../capcut-edit/SKILL.md) |
| `color-grading` | `kajisho5/color-grading-skill` | Deterministic colour grading / colour correction execution Skill for the AI Video Production Ecosystem. Use it when a caller (normally video-production-agent) has already decided w | [SKILL.md](../../color-grading/SKILL.md) |
| `color-grading-finishing` | `calesthio/generative-media-skills` | Provider-independent color grading and finishing direction for generated video, ads, trailers, product films, social clips, explainers, and mixed-source edits. Use when planning, d | [SKILL.md](../../color-grading-finishing/SKILL.md) |
| `ffmpeg-skill` | `kajisho5/ffmpeg-skill` | Edit video and audio with local FFmpeg: cut, join, reframe, speed, captions, overlays, silence removal, sync, loudness, HDR to SDR, platform exports and checks. Use whenever the us | [SKILL.md](../../ffmpeg-skill/SKILL.md) |

## 3. Subtitles, Transcription, Captions, Hooks & Platform Packaging

> *Also in this stage (see [Complete skill index](./skills-index.md) for full details):* short-form hook and platform copy skills (`viral-hooks` — [SKILL.md](../../viral-hooks/SKILL.md), plus `viral-youtube-shorts`, `viral-instagram-reels`, `viral-captions-and-ctas`) and YouTube packaging/repurposing helpers (`yt-title-optimizer` — [SKILL.md](../../yt-title-optimizer/SKILL.md), `yt-thumbnail-brief` — [SKILL.md](../../yt-thumbnail-brief/SKILL.md), plus `yt-description-writer`, `yt-repurposer`).

| Skill | Source Repo | Summary | Path |
| :--- | :--- | :--- | :--- |
| `faster-whisper` | `ThePlasmak/faster-whisper` | Local speech-to-text using faster-whisper. 4-6x faster than OpenAI Whisper with identical accuracy; GPU acceleration enables ~20x realtime transcription. SRT/VTT/TTML/CSV subtitles | [SKILL.md](../../faster-whisper/SKILL.md) |
| `remotion-captions` | `remotion-dev/skills` | Transcribing, displaying and animating captions | [SKILL.md](../../remotion-captions/SKILL.md) |
| `tiktok-captions` | `kostja94/marketing-skills` | Creates TikTok video scripts, SEO captions, 9:16 safe-zone layouts, and organic-to-Spark-Ads hooks when optimizing For You discovery or search intent. For paid campaign budgets and | [SKILL.md](../../tiktok-captions/SKILL.md) |

## 4. B-Roll Sourcing & Talking-Head Overlays

| Skill | Source Repo | Summary | Path |
| :--- | :--- | :--- | :--- |
| `find-broll` | `louisedesadeleer/b-roll-finder` | Source b-roll for a video edit — classify each moment, scope the search, return vetted candidates, place on the word. Use when the user says "find b-roll", "/find-broll", "source c | [SKILL.md](../../find-broll/SKILL.md) |
| `lower-thirds` | `iart-ai/motion-skills` | Make animated lower thirds and other broadcast overlays (name straps, corner bugs, subscribe reminders, scripture or song titles) as transparent video files, drawn frame by frame i | [SKILL.md](../../lower-thirds/SKILL.md) |
| `media-use` | `heygen-com/hyperframes` | Get or make any media for a HyperFrames video - music, sound effects, images, icons, logos, voiceover, avatar and generated video, transcripts, cutouts, colour grades and looks - w | [SKILL.md](../../media-use/SKILL.md) |
| `talking-head-b-roll` | `iart-ai/motion-skills` | Add b-roll motion graphics to a talking-head video. Transcribes the recording with word timings, decides line by line when the speaker is shown, when a graphic is laid over them an | [SKILL.md](../../talking-head-b-roll/SKILL.md) |

## 5. Audio, Backsound, SFX & Mastering

| Skill | Source Repo | Summary | Path |
| :--- | :--- | :--- | :--- |
| `add-sfx` | `remotion-dev/remotion` | Add a new sound effect to @remotion/sfx | [SKILL.md](../../add-sfx/SKILL.md) |
| `audio-mixing-mastering` | `calesthio/generative-media-skills` | Provider-independent audio mixing and mastering direction for AI agents finishing generated videos, ads, trailers, explainers, podcasts, recuts, avatar clips, music videos, documen | [SKILL.md](../../audio-mixing-mastering/SKILL.md) |
| `openverse-sfx` | `Varnan-Tech/opendirectory` | Add a licensed soundtrack to any video for $0 with beat-matched music, Openverse sound effects, -16 LUFS mastering, and FFmpeg verification. Searches 5.2M free CC0/CC-BY/public-dom | [SKILL.md](../../openverse-sfx/SKILL.md) |
| `soundtrack` | `iart-ai/javascript-animation-skills` | This skill should be used when the user asks to "add music to the animation", "make the music in code", "synthesize a soundtrack", "compose background music that fits the cuts", "s | [SKILL.md](../../soundtrack/SKILL.md) |

## 6. Anti-AI-Slop Direction, Motion Craft & Hand-Drawn

| Skill | Source Repo | Summary | Path |
| :--- | :--- | :--- | :--- |
| `animation-basics` | `VideoZero/skills` | Animation theory covering the 12 principles of animation and timing guidance. Use when designing motion, choosing easing approaches, or improving animation quality. | [SKILL.md](../../animation-basics/SKILL.md) |
| `animation-principles` | `iart-ai/motion-skills` | This skill should be used when the user asks to "make this animation feel natural", "fix motion that feels stiff/floaty/cheap", "my animation looks robotic", "choose an easing curv | [SKILL.md](../../animation-principles/SKILL.md) |
| `cinematic-camera` | `Liamrjohnston/remotion-motion-graphics-skill` | Continuous-scene Remotion camera system with mandatory intake, approved-reference review, anti-neon rules, and first-pass QA. | [SKILL.md](../../cinematic-camera/SKILL.md) |
| `cut-the-curve` | `heygen-com/hyperframes` | The technique catalog: five velocity-matched SEAMS (zoom-through, INVERSE zoom-through, cut-the-curve, waterfall cut, rack-focus blur-cut) plus the two in-scene techniques — waterf | [SKILL.md](../../cut-the-curve/SKILL.md) |
| `hand-drawn-diagrams` | `nexu-io/open-design` | Generate hand-drawn Excalidraw diagrams from a prompt — animated SVG, hosted edit link, and PNG export. Works with Claude Code, Codex, Gemini CLI, and any agent supporting standard | [SKILL.md](../../hand-drawn-diagrams/SKILL.md) |
| `motion-art-direction` | `iart-ai/motion-skills` | This skill should be used when the user asks to "direct a motion graphics video", "do creative/art direction for a video", "define a motion language", "set the tone and pacing", "m | [SKILL.md](../../motion-art-direction/SKILL.md) |
| `motion-doctrine` | `heygen-com/hyperframes` | GATEWAY — load FIRST before composing any HyperFrames animation or video. The high-level motion law that makes a multi-scene video feel like ONE continuous camera move instead of a | [SKILL.md](../../motion-doctrine/SKILL.md) |
| `motion-effects` | `charlie947/motion-graphics-skills` | Build any of 16 premium motion effects from scratch in your own brand, as one 8-second looping HTML file with window.seek(seconds) so it exports frame-exact to MP4 or GIF. Interfac | [SKILL.md](../../motion-effects/SKILL.md) |
| `no-slop-motion` | `ferndesk/no-slop-motion` | Make a launch film, brand film, product announcement or promo video for a company that looks directed, not AI-generated. Use when someone asks for a launch video, brand video, sizz | [SKILL.md](../../no-slop-motion/SKILL.md) |
| `reference-to-motion` | `charlie947/motion-graphics-skills` | Turn references you admire into a scene-by-scene Claude Motion prompt for your own topic and brand. Takes a video for the moves (screenshots, frames or a contact sheet of a reel or | [SKILL.md](../../reference-to-motion/SKILL.md) |
| `seam-craft` | `heygen-com/hyperframes` | Render-correctness doctrine for scene-to-scene seams in HyperFrames launch videos — the prerequisites that make transitions composite correctly on the master timeline. Load when as | [SKILL.md](../../seam-craft/SKILL.md) |
| `video-motion-graphics` | `dylantarre/animation-principles` | Use when creating After Effects compositions, Premiere Pro motion, video titles, explainer videos, or broadcast motion graphics. | [SKILL.md](../../video-motion-graphics/SKILL.md) |

## 7. Remotion Video Suite

| Skill | Source Repo | Summary | Path |
| :--- | :--- | :--- | :--- |
| `remotion-best-practices` | `remotion-dev/skills` | Router for all Remotion skills | [SKILL.md](../../remotion-best-practices/SKILL.md) |
| `remotion-create` | `remotion-dev/skills` | Create a new Remotion video | [SKILL.md](../../remotion-create/SKILL.md) |
| `remotion-docs` | `remotion-dev/skills` | Search Remotion documentation | [SKILL.md](../../remotion-docs/SKILL.md) |
| `remotion-elements` | `remotion-dev/skills` | Installs Elements, reusable video components such as titles, backgrounds, charts and caption styles, into a Remotion project with `npx remotion elements use`. Registers Element lib | [SKILL.md](../../remotion-elements/SKILL.md) |
| `remotion-interactivity` | `remotion-dev/skills` | Structures Remotion markup so layers, timing and styles are editable in Remotion Studio. Use when writing a new composition or restructuring existing markup. | [SKILL.md](../../remotion-interactivity/SKILL.md) |
| `remotion-license` | `remotion-dev/skills` | Answer Remotion licensing questions, open checkout for a configured license, and manage project members and invitations. | [SKILL.md](../../remotion-license/SKILL.md) |
| `remotion-maps` | `remotion-dev/skills` | Remotion Map animation knowledge | [SKILL.md](../../remotion-maps/SKILL.md) |
| `remotion-markup` | `remotion-dev/skills` | Content, animation and effects best practices | [SKILL.md](../../remotion-markup/SKILL.md) |
| `remotion-multimedia` | `remotion-dev/skills` | Interacting with Mediabunny | [SKILL.md](../../remotion-multimedia/SKILL.md) |
| `remotion-render` | `remotion-dev/skills` | Export a Remotion video, still image, or editable OpenTimelineIO timeline | [SKILL.md](../../remotion-render/SKILL.md) |
| `remotion-saas` | `remotion-dev/skills` | Build an app with Remotion | [SKILL.md](../../remotion-saas/SKILL.md) |
| `remotion-studio` | `remotion-dev/skills` | Preview a Remotion video | [SKILL.md](../../remotion-studio/SKILL.md) |
| `remotion-to-hyperframes` | `heygen-com/hyperframes` | Bring existing video code or footage into HyperFrames and verify it frame by frame against the original - Remotion first, also Motion Canvas, Lottie, Three.js, p5.js, canvas or pla | [SKILL.md](../../remotion-to-hyperframes/SKILL.md) |
| `remotion-upgrade` | `remotion-dev/skills` | Upgrade Remotion, and related packages | [SKILL.md](../../remotion-upgrade/SKILL.md) |
| `remotion-video` | `iart-ai/motion-skills` | This skill should be used when the user asks to "make a video with Remotion", "create a programmatic/data-driven video in React", "render an MP4/GIF from code", "animate with useCu | [SKILL.md](../../remotion-video/SKILL.md) |

## 8. HyperFrames Suite & Animated Blocks

| Skill | Source Repo | Summary | Path |
| :--- | :--- | :--- | :--- |
| `canopy-part-title` | `heygen-com/hyperframes` | Leaves sweep through the frame and part to reveal the headline. HyperFrames block, 1920×1080, 12s, 11 variables. | [SKILL.md](../../canopy-part-title/SKILL.md) |
| `code-slice-hero` | `heygen-com/hyperframes` | A tiled headline surface flips cell by cell under a sweeping depth field to reveal the rear headline. HyperFrames block, 1920×1080, 8s, 18 variables. | [SKILL.md](../../code-slice-hero/SKILL.md) |
| `cuboid-carousel` | `heygen-com/hyperframes` | A chain of bevelled cuboids rides a travelling wave as a content carousel. HyperFrames block, 1920×1080, 6.666666666666667s, 40 variables. | [SKILL.md](../../cuboid-carousel/SKILL.md) |
| `figma` | `heygen-com/hyperframes` | Bring Figma into a HyperFrames video - rendered assets, brand tokens, components, storyboard frames as reconstructed motion (frames read as states, not slides), shaders and connect | [SKILL.md](../../figma/SKILL.md) |
| `frost-sequence-camera-orbit` | `heygen-com/hyperframes` | An orbiting camera follows an ice logo as it breaks apart, reforms into two text moments, and fades. HyperFrames block, 1920×1080, 22.5s, 216 variables. | [SKILL.md](../../frost-sequence-camera-orbit/SKILL.md) |
| `glass-shard-title` | `heygen-com/hyperframes` | Glass shards fly in through fog and tile themselves into the headline. HyperFrames block, 1920×1080, 12.16s, 19 variables. | [SKILL.md](../../glass-shard-title/SKILL.md) |
| `hyperframes` | `heygen-com/hyperframes` | Read first to make, edit, animate or render any video with HyperFrames (HTML rendered to video), including launch films, explainers, music videos, charts, maps, vertical clips, tit | [SKILL.md](../../hyperframes/SKILL.md) |
| `hyperframes-cli` | `heygen-com/hyperframes` | HyperFrames CLI - scaffold, check frames, edit timelines, preview, render, share and project history; read JSON and recover from failures. | [SKILL.md](../../hyperframes-cli/SKILL.md) |
| `hyperframes-registry` | `heygen-com/hyperframes` | About 450 ready-made HyperFrames blocks and components installed as editable source - transitions, overlays, titles, kinetic type, captions, charts, map overlays, 3D, camera moves. | [SKILL.md](../../hyperframes-registry/SKILL.md) |
| `orbit-card` | `heygen-com/hyperframes` | A single feature card orbits a dot sphere on approved Blender camera motion. HyperFrames block, 1920×1080, 10s, 4 variables. | [SKILL.md](../../orbit-card/SKILL.md) |
| `reverse-any-video` | `heygen-com/hyperframes` | Rebuild any video file as an editable HyperFrames project - motion graphics, talking heads, live action or AI-generated footage - checked against the original frame by frame. Use t | [SKILL.md](../../reverse-any-video/SKILL.md) |
| `slideshow` | `heygen-com/hyperframes` | Build a HyperFrames slideshow to present live - slides, fragment reveals, branching hotspots and presenter mode with speaker notes, served by `hyperframes present` - or turn an exi | [SKILL.md](../../slideshow/SKILL.md) |
| `style-sampling` | `heygen-com/hyperframes` | Make a new episode in a proven video style - Collage Explainer, Finance Explainer, Animated Science Explainer, 3D Brand Explainer, 3D True Crime - on the person's topic. Use for "a | [SKILL.md](../../style-sampling/SKILL.md) |
| `wireframe-portal-title` | `heygen-com/hyperframes` | A wireframe portal bursts open, the title comes through, then its letters swap into a second phrase. HyperFrames block, 1920×1080, 8s, 9 variables. | [SKILL.md](../../wireframe-portal-title/SKILL.md) |

## 9. Code-Driven Explainers, Charts, WebGL/3D, Manim & Motion Canvas

> *WebGL & 3D highlights (see [Complete skill index](./skills-index.md) for all animation skills):* GLSL fragment shaders and transitions (`shader-glsl` — [SKILL.md](../../shader-glsl/SKILL.md)), Three.js / R3F 3D motion (`threejs-animation` — [SKILL.md](../../threejs-animation/SKILL.md)), and canvas/GPU particle emitters (`particle-system` — [SKILL.md](../../particle-system/SKILL.md)).

| Skill | Source Repo | Summary | Path |
| :--- | :--- | :--- | :--- |
| `animated-infographic` | `iart-ai/motion-skills` | This skill should be used when the user asks to "make an animated infographic", "create an infographic video", "build an infographic animation", "animate an explainer infographic", | [SKILL.md](../../animated-infographic/SKILL.md) |
| `chart-animation` | `iart-ai/motion-skills` | This skill should be used when the user asks to "make a bar chart race", "turn a CSV into a video", "make a motion graphic from these numbers/percentages/statistics" (any short vid | [SKILL.md](../../chart-animation/SKILL.md) |
| `explainer-video` | `iart-ai/motion-skills` | This skill should be used when the user asks to "make an explainer video", "a 30-second explainer" (any request for an N-second explainer is a video, even without the word), "turn  | [SKILL.md](../../explainer-video/SKILL.md) |
| `javascript-animation` | `iart-ai/motion-skills` | This skill should be used when the user asks to "draw every frame in JavaScript", "make an animation with no image assets", "animate this in code / on a canvas", "make a hand-drawn | [SKILL.md](../../javascript-animation/SKILL.md) |
| `manim-composer` | `adithya-s-k/manim_skill` | Trigger when: (1) User wants to create an educational/explainer video, (2) User has a vague concept they want visualized, (3) User mentions "3b1b style" or "explain like 3Blue1Brow | [SKILL.md](../../manim-composer/SKILL.md) |
| `manimce-best-practices` | `adithya-s-k/manim_skill` | Trigger when: (1) User mentions "manim" or "Manim Community" or "ManimCE", (2) Code contains `from manim import *`, (3) User runs `manim` CLI commands, (4) Working with Scene, Math | [SKILL.md](../../manimce-best-practices/SKILL.md) |
| `manimgl-best-practices` | `adithya-s-k/manim_skill` | Trigger when: (1) User mentions "manimgl" or "ManimGL" or "3b1b manim", (2) Code contains `from manimlib import *`, (3) User runs `manimgl` CLI commands, (4) Working with Interacti | [SKILL.md](../../manimgl-best-practices/SKILL.md) |
| `motion-canvas` | `VideoZero/skills` | Motion Canvas framework reference covering project setup, core concepts (generators, signals, refs, scene hierarchy, timing, utilities), and 2D components (shapes, paths, text, med | [SKILL.md](../../motion-canvas/SKILL.md) |
| `motion-canvas-agent` | `VideoZero/skills` | Agent tooling for Motion Canvas — seek, screenshot, scene graph inspection, settings control, and rendering via HTTP API. Use when an agent needs to visually verify, screenshot, in | [SKILL.md](../../motion-canvas-agent/SKILL.md) |
| `repo-launch-video` | `iart-ai/motion-skills` | Make a short launch or release video for a software project from its own repository. Reads the README, package manifest, changelog and examples, collects only facts the repo states | [SKILL.md](../../repo-launch-video/SKILL.md) |
