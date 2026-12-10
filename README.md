# Shorts Maker

Type an idea, get a finished vertical short: script, voice, pictures, captions and a subscribe/follow intro.
Free, open source (MIT) and everything runs on your own computer.

## Features

- **Story formats**: Fact explainer, Mystery, Countdown, What if..., Myth vs truth, Legend, Journey. Each one gives the script a beat structure (hook, setup, twist...).
- **Narrator tones** (documentary, mysterious, energetic, dramatic, friendly, playful) that change both the writing and the voice speed.
- **Endings**: invite to follow, cliffhanger, seamless loop, or a question for the comments.
- **Story world**: one line of look and setting that is worked into every picture so a video or series feels like one story.
- **Custom project editor** with per-scene rewrite (presets or your own instruction), hook suggestions, reorder and picture controls.
- **Multi-part series**: plan 3-6 connected parts; each part recaps the last and teases the next, with a "PART n/N" badge.
- Stock footage (Pixabay/Pexels) or AI pictures made locally with stable-diffusion.cpp.
- **Agent Town** (the home screen): districts with their own crew of AI agents (scout, writer, director, editor, publisher). The What If Studio invents "What if...?" ideas and turns them into videos; the TikTok Shop Market makes sales videos for your saved products. Switch on autopilot per district, set a daily limit, or order a video by hand, and watch the agents work on a live map. Each district has a **Growth agent** for its own TikTok account: it schedules each video at your best posting times, writes a pinned comment that gets replies, orders a follow-up when a video does far better than usual, and steers the scout toward what your audience likes (from the view and follower numbers you add).
- **Send to TikTok drafts**: connect each district to its own TikTok account (official TikTok API, free; set up your TikTok app once in Settings). At each video's posting time the Publisher agent sends it to your TikTok drafts; you get a notification, paste the caption and tap Post.
- **AI creator (UGC) hooks**: the first scene shows a creator talking to the camera. *Free creator* makes your creator photo talk along with the voice, on your own computer. *Higgsfield creator* (optional, paid) turns the photo into a real AI video of the person holding the product and saying the hook, with lip-sync (Kling 2.6 through the Higgsfield API, key in Settings). Switch it per Agent Town district or on the TikTok Shop tab.
- **TikTok Shop mode**: add a product (name, features, price, photos) and get 1, 3 or 6 sales videos in one click, each in a different style (3 reasons, problem then fix, viral find, old vs new, demo, gift idea). The script only uses the features you enter, product photos appear in the hook and ending, and each video comes with a caption and hashtags ready to paste.
- **Song Visualizer** (a daily "wait for 0" video): a glowing ball is trapped inside rings that each have a turning opening. It bounces to the beat; when it slips into the opening it rides there while the rings break one after another and the number (rings left) counts down to 0. Two looks: *Rainbow* (about 200 colorful rings with swirling openings) and *Tunnel* (thousands of rings streaming past). The moves follow the song: beats and loud parts come from your song file, or from the BPM plus a chill/medium/hype feel when you'll add the song in TikTok. Upload a song file to put the song in the video. Optional bounce sounds. Command line: `python visualizer.py --bpm 110 --feel medium --title "Song name"`.
- 30-90 second videos, subscribe / follow / both intro buttons, resume after a failure, auto-update, dark theme.

## Install

1. Install [Python 3.10+](https://www.python.org/downloads/) and [Ollama](https://ollama.com), then run `ollama pull llama3.2`.
2. Download this repository (green **Code** button, **Download ZIP**) and unzip it.
3. Windows: double-click `Start Shorts Maker.bat`. Mac: double-click `Start Shorts Maker.command` (first time, see below).
4. Your browser opens. Add a free [Pixabay key](https://pixabay.com/api/docs/) in **Settings**, or use AI pictures.

Mac, first run only: `xattr -dr com.apple.quarantine <folder>` and `chmod +x "Start Shorts Maker.command"`.
AI pictures need a GPU (Windows) or Apple silicon; Intel Macs should use stock footage.

It keeps itself up to date **while it's open**: every 2 minutes it checks GitHub (source in `update_source.txt`). When there's a new version it waits for the current video to finish, installs it, restarts in the same window and refreshes your page. No need to close anything. Settings has a **Check for updates now** button.

## Layout

| File | What it does |
| --- | --- |
| `app.py` | Local web server and job runner |
| `ui.py` | The whole web page (HTML/CSS/JS) |
| `story.py` | Story formats, tones, endings, series helpers |
| `town.py` | Agent Town: districts, crews, orders, autopilot and daily limits |
| `tiktok.py` | TikTok sign-in (Login Kit for Desktop, PKCE) and uploading to drafts |
| `ugc.py` | AI creator hooks: free talking photo and the Higgsfield client |
| `visualizer.py` | Song Visualizer: beat detection, the ring-escape ball, optional bounce sounds and drawing |
| `shop.py` | TikTok Shop product formats, prompt, captions, saved products |
| `shorts_maker.py` | Script writing, voice, visuals, video building |
| `ai_images.py` | Local AI picture setup and generation |
| `updater.py` | Self-updater |
| `tests/` | Offline unit tests: `python -m unittest discover tests` |

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). AI can state false facts: always check a script before posting.

License: [MIT](LICENSE)
