"""Offline tests: no network, no Ollama. Run with:  python -m unittest discover tests"""
import json, os, re, sys, tempfile, time, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SHORTS_SETTINGS_DIR", tempfile.mkdtemp())

import shop  # noqa: E402
import story  # noqa: E402
import town  # noqa: E402
import ugc  # noqa: E402
import tiktok  # noqa: E402
import shorts_maker as sm  # noqa: E402
import clipper  # noqa: E402
import shapedrop  # noqa: E402


class StoryTests(unittest.TestCase):
    def test_normalize_defaults(self):
        s = story.normalize({"format": "nope", "tone": "x", "ending": "y"})
        self.assertEqual((s["format"], s["tone"], s["ending"]),
                         (story.DEFAULT_FORMAT, story.DEFAULT_TONE, story.DEFAULT_ENDING))
        self.assertIsNone(story.normalize("junk"))

    def test_every_format_has_beats_and_block(self):
        for key, fmt in story.STORY_FORMATS.items():
            self.assertGreaterEqual(len(fmt["beats"]), 4, key)
            block = story.story_block(story.normalize({"format": key}))
            self.assertIn(fmt["name"], block)

    def test_series_clean_and_parts(self):
        s = story.fallback_series("Ancient Egypt", 4, "mystery", "dramatic")
        self.assertEqual(len(s["parts"]), 4)
        first, last = story.story_for_part(s, 0), story.story_for_part(s, 3)
        self.assertEqual(first["ending"], "cliffhanger")
        self.assertEqual(last["ending"], "follow")
        self.assertEqual(last["part"], 4)
        with self.assertRaises(ValueError):
            story.clean_series({"parts": [{"idea": "only one"}]})

    def test_series_roundtrip(self):
        d = tempfile.mkdtemp()
        s = story.fallback_series("Space", 3, "journey", "friendly")
        story.save_series(d, [s])
        self.assertTrue(story.mark_part_done(d, s["id"], 1, "a.mp4"))
        self.assertEqual(story.load_series(d)[0]["parts"][1]["video"], "a.mp4")

    def test_speech_rate(self):
        self.assertEqual(story.speech_rate({"tone": "energetic"}), "+8%")


class ScriptTests(unittest.TestCase):
    def test_clamp_seconds(self):
        self.assertEqual(sm.clamp_seconds(5), 30)
        self.assertEqual(sm.clamp_seconds(500), 90)

    def test_clean_script_keeps_beat(self):
        raw = {"title": "T", "description": "D", "scenes": [
            {"narration": "One.", "beat": "Hook", "visual_query": "a", "image_prompt": "p"},
            {"narration": "Two.", "beat": "Twist", "visual_query": "b", "image_prompt": "q"}]}
        script = sm.clean_script(raw)
        self.assertEqual(script["scenes"][1]["beat"], "Twist")


class ShopTests(unittest.TestCase):
    PRODUCT = {"name": "Portable Mini Blender", "features": "- Blends in 30 seconds\nUSB-C charging\n\n",
               "price": "$24.99", "photos": ["1.jpg", "../../etc/passwd"]}

    def test_normalize_product(self):
        p = shop.normalize_product(self.PRODUCT)
        self.assertEqual(p["features"], ["Blends in 30 seconds", "USB-C charging"])
        self.assertEqual(p["photos"], ["1.jpg"])
        self.assertRegex(p["id"], r"^[0-9a-f]{8}$")
        self.assertIsNone(shop.normalize_product({"name": "  "}))

    def test_story_keeps_shop(self):
        s = story.normalize({"shop": {"format": "nope", "cta": "bio", "product": self.PRODUCT}})
        self.assertEqual((s["shop"]["format"], s["shop"]["cta"]), (shop.DEFAULT_FORMAT, "bio"))
        self.assertEqual(s["tone"], "friendly")
        self.assertIn("Portable Mini Blender", story.story_block(s))

    def test_every_format_builds_a_prompt(self):
        plan = sm.length_plan(30)
        for key, fmt in shop.SHOP_FORMATS.items():
            s = shop.normalize({"format": key, "product": self.PRODUCT})
            prompt = shop.build_prompt(s, plan)
            self.assertIn(fmt["name"], prompt)
            self.assertIn("$24.99", prompt)
            self.assertGreaterEqual(len(fmt["beats"]), 4, key)

    def test_batch_formats_are_different(self):
        picks = shop.formats_for_batch("gift", 3)
        self.assertEqual(picks[0], "gift")
        self.assertEqual(len(set(picks)), 3)
        self.assertEqual(len(shop.formats_for_batch("x", 99)), len(shop.SHOP_FORMATS))

    def test_caption_and_hashtags(self):
        s = shop.normalize({"product": self.PRODUCT})
        script = {"title": "You need this #shorts", "description": "Smoothies anywhere. #blender", "scenes": []}
        out = shop.finish_script(script, s, ["#Smoothie", "blender", "#!!"])
        self.assertNotIn("#shorts", out["title"])
        caption, tags = out["description"].split("\n\n")
        self.assertEqual(caption, "Smoothies anywhere.")
        self.assertIn("#tiktokshop", tags)
        self.assertEqual(tags.split().count("#blender"), 1)

    def test_products_roundtrip(self):
        d = tempfile.mkdtemp()
        p = shop.save_product(d, shop.normalize_product(self.PRODUCT))
        self.assertEqual(shop.load_products(d)[0]["name"], "Portable Mini Blender")
        shop.delete_product(d, p["id"])
        self.assertEqual(shop.load_products(d), [])


class TownTests(unittest.TestCase):
    def test_role_for(self):
        self.assertEqual(town.role_for("Writing the script..."), "writer")
        self.assertEqual(town.role_for("Scene 2 of 5: recording the voice..."), "director")
        self.assertEqual(town.role_for("Scene 2 of 5: adding captions and assembling..."), "editor")
        self.assertEqual(town.role_for("Scouting for fresh What if ideas..."), "scout")

    def test_clean_ideas(self):
        ideas = town.clean_ideas({"ideas": ["What if the Moon vanished", "the oceans froze?", "What if the Moon vanished?",
                                            {"idea": "What if trees could walk?"}, "hi"]}, avoid=["What if trees could walk?"])
        self.assertEqual(ideas, ["What if the Moon vanished?", "What if the oceans froze?"])

    def test_orders_settings_and_limits(self):
        t = town.Town(tempfile.mkdtemp())
        t.add_order("whatif", idea="a", by="auto")
        t.add_order("shop", product_id="x", by="you")
        self.assertEqual(t.next_order()["district"], "shop")   # your orders go first
        self.assertEqual(t.update_settings("whatif", {"per_day": 99, "autopilot": 1})["per_day"], town.MAX_PER_DAY)
        t.update_settings("whatif", {"per_day": 1})
        self.assertTrue(t.room_today("whatif"))
        t.record_video("whatif", {"name": "v.mp4", "title": "T"}, "a")
        self.assertFalse(t.room_today("whatif"))
        again = town.Town(os.path.dirname(t.path))   # saved to disk
        self.assertTrue(again.data["settings"]["whatif"]["autopilot"])
        self.assertEqual(len(again.snapshot()["districts"]), 2)
        with self.assertRaises(ValueError):
            t.add_order("nope")

    def test_shop_round_robin(self):
        t = town.Town(tempfile.mkdtemp())
        picks = [t.next_shop_pick([{"id": "a"}, {"id": "b"}], ["f1", "f2"]) for _ in range(4)]
        self.assertEqual(len({(p["id"], f) for p, f in picks}), 4)


class GrowthTests(unittest.TestCase):
    def test_parse_times(self):
        self.assertEqual(town.parse_times("7pm, 11:00; 3pm junk 25:00 12am"), ["00:00", "11:00", "15:00", "19:00"])

    def test_post_slots_dont_collide(self):
        t = town.Town(tempfile.mkdtemp())
        t.update_settings("shop", {"post_times": "10:00, 18:00", "account": "@my shop!"})
        self.assertEqual(t.data["settings"]["shop"]["account"], "@myshop")
        first = t.next_post_slot("shop")
        t.record_video("shop", {"name": "a.mp4", "title": "A"}, "A", post_at=first)
        second = t.next_post_slot("shop")
        self.assertGreater(second, first)
        self.assertIn(time.strftime("%H:%M", time.localtime(second)), ("10:00", "18:00"))

    def test_winners_and_scores(self):
        t = town.Town(tempfile.mkdtemp())
        for n, views in enumerate([100, 120, 90, 900]):
            t.record_video("shop", {"name": f"{n}.mp4", "title": str(n)}, str(n), order={"format": "gift" if n == 3 else "demo"})
            t.set_stats(f"{n}.mp4", views=views, followers=n)
        self.assertEqual([m["name"] for m in t.winners("shop")], ["3.mp4"])
        t.mark_followed_up("3.mp4")
        self.assertEqual(t.winners("shop"), [])
        self.assertEqual(t.format_scores("shop")[0][0], "gift")
        self.assertEqual(t.find_made("0.mp4")["status"], "posted")
        snap = [d for d in t.snapshot()["districts"] if d["key"] == "shop"][0]
        self.assertEqual((snap["followers"], snap["views"]), (6, 1210))
        self.assertEqual(len(snap["agents"]), 6)


class UGCTests(unittest.TestCase):
    def test_normalize(self):
        self.assertIsNone(ugc.normalize({"engine": "off"}))
        self.assertEqual(ugc.normalize({"engine": "free", "creator": "../x"}), {"engine": "free", "creator": "shop"})
        s = story.normalize({"format": "whatif", "ugc": {"engine": "higgsfield", "creator": "whatif"}})
        self.assertEqual(s["ugc"]["engine"], "higgsfield")

    def test_payload(self):
        p = ugc.hf_payload("https://x/y.jpg", 'This "tiny" blender is wild.', {"name": "Mini Blender"}, seconds=8)
        self.assertEqual((p["duration"], p["sound"], p["aspect_ratio"]), (10, "on", "9:16"))
        self.assertIn("Mini Blender", p["prompt"])
        self.assertNotIn('"tiny"', p["prompt"])
        self.assertEqual(ugc.hf_payload("u", "Hi there friend.", seconds=3)["duration"], 5)

    def test_needs_key(self):
        with self.assertRaises(ugc.UGCError):
            ugc.Higgsfield("", "")

    def test_talking_photo(self):
        from PIL import Image
        d = tempfile.mkdtemp()
        Image.new("RGB", (600, 800), (200, 120, 90)).save(os.path.join(d, "face.jpg"))
        audio = os.path.join(d, "a.mp3")
        sm.run_ffmpeg([sm.FFMPEG, "-y", "-f", "lavfi", "-i", "sine=frequency=300:duration=1.5", audio], "test audio")
        out = ugc.talking_photo(os.path.join(d, "face.jpg"), audio, 1.5, os.path.join(d, "o.mp4"), sm.FFMPEG, size=(270, 480))
        self.assertGreater(os.path.getsize(out), 1000)
        self.assertGreater(sm.audio_seconds(out), 1.3)


class TikTokTests(unittest.TestCase):
    def test_chunks(self):
        self.assertEqual(tiktok.chunk_plan(1000), (1000, 1))
        self.assertEqual(tiktok.chunk_plan(50_000_123), (10_000_000, 5))   # TikTok's own example
        size = 12_000_000
        chunk, n = tiktok.chunk_plan(size)
        self.assertEqual((chunk, n), (10_000_000, 1))   # last chunk absorbs the leftover bytes

    def test_pkce_and_url(self):
        import hashlib, urllib.parse
        v, c = tiktok.new_pkce()
        self.assertTrue(43 <= len(v) <= 128)
        self.assertEqual(c, hashlib.sha256(v.encode()).hexdigest())
        q = urllib.parse.parse_qs(urllib.parse.urlparse(tiktok.authorize_url("ck", 8765, "st", c)).query)
        self.assertEqual(q["redirect_uri"], ["http://localhost:8765/tiktok/callback/"])
        self.assertEqual(q["code_challenge_method"], ["S256"])
        self.assertIn("video.upload", q["scope"][0])

    def test_due_to_send(self):
        t = town.Town(tempfile.mkdtemp())
        t.record_video("shop", {"name": "a.mp4", "title": "A", "description": "cap"}, "A", post_at=time.time() - 5)
        t.record_video("shop", {"name": "b.mp4", "title": "B"}, "B", post_at=time.time() + 3600)
        self.assertEqual([m["name"] for m in t.due_to_send("shop")], ["a.mp4"])
        t.mark_sent("a.mp4", error="boom")
        self.assertEqual(t.due_to_send("shop"), [])   # waits before retrying
        t.mark_sent("a.mp4", "pid1")
        self.assertEqual(t.find_made("a.mp4")["status"], "sent")
        self.assertEqual(t.find_made("a.mp4")["caption"], "cap")
        t.set_stats("a.mp4", posted=False)
        self.assertEqual(t.find_made("a.mp4")["status"], "sent")



class LibraryTests(unittest.TestCase):
    def test_every_video_shows_with_its_source(self):
        import app
        out = tempfile.mkdtemp()
        old_out, old_town = sm.OUTPUT_DIR, app.TOWN
        sm.OUTPUT_DIR = out
        app.TOWN = town.Town(tempfile.mkdtemp())
        try:
            def make(name, notes):
                open(os.path.join(out, name + ".mp4"), "wb").close()
                with open(os.path.join(out, name + ".txt"), "w", encoding="utf-8") as f:
                    f.write(notes)
            make("20261204-100000-agent", "Agent video\n\nCaption")
            make("20261204-110000-mine", "My video\n\nCaption\n\n--- script (check the facts!) ---\n- hi")
            make("20261204-120000-product", "Product video\n\nCap\n\n--- product ---\nMug\n")
            app.TOWN.record_video("shop", {"name": "20261204-100000-agent.mp4", "title": "Agent video"}, "x",
                                  post_at=time.time() + 3600)
            items = {it["name"][:15]: it for it in app.list_videos()}
            self.assertEqual(len(items), 3)
            self.assertEqual(items["20261204-100000"]["source"], "shop")
            self.assertEqual(items["20261204-100000"]["status"], "ready")
            self.assertIn("post_at", items["20261204-100000"])
            self.assertEqual(items["20261204-110000"]["source"], "create")
            self.assertEqual(items["20261204-120000"]["source"], "shop_tab")
            self.assertEqual(app.list_videos()[0]["title"], "Product video")   # newest first
        finally:
            sm.OUTPUT_DIR, app.TOWN = old_out, old_town


class VoiceTests(unittest.TestCase):
    def test_offline_voice_steps_in_when_online_fails(self):
        calls = []

        async def broken(*a, **k):
            raise ConnectionError("Cannot connect to host speech.platform.bing.com")
        old = (sm.synth, sm.offline_voice, sm.time.sleep)
        sm.synth = broken
        sm.offline_voice = lambda text, path, rate="+0%": calls.append(text)
        sm.time.sleep = lambda s: None
        sm._ONLINE_DOWN.update(until=0, upgraded=True)
        try:
            warnings = []
            path = os.path.join(tempfile.mkdtemp(), "v.mp3")
            self.assertEqual(sm.make_voice("Hello there", "en-US-GuyNeural", path, warnings=warnings), [])
            self.assertEqual(calls, ["Hello there"])
            self.assertTrue(any("built-in voice" in w for w in warnings))
            self.assertGreater(sm._ONLINE_DOWN["until"], time.time())   # later scenes skip straight to offline
            sm.make_voice("Second", "en-US-GuyNeural", path, warnings=warnings)
            self.assertEqual(len(warnings), 1)
        finally:
            sm.synth, sm.offline_voice, sm.time.sleep = old
            sm._ONLINE_DOWN.update(until=0, upgraded=False)

    def test_clear_error_when_no_voice_at_all(self):
        async def broken(*a, **k):
            raise ConnectionError("offline")

        def no_offline(*a, **k):
            raise sm.PipelineError("no offline voice")
        old = (sm.synth, sm.offline_voice, sm.time.sleep)
        sm.synth, sm.offline_voice, sm.time.sleep = broken, no_offline, (lambda s: None)
        sm._ONLINE_DOWN.update(until=0, upgraded=True)
        try:
            with self.assertRaises(sm.PipelineError) as ctx:
                sm.make_voice("Hi", "en-US-GuyNeural", os.path.join(tempfile.mkdtemp(), "v.mp3"))
            self.assertIn("ConnectionError: offline", str(ctx.exception))
        finally:
            sm.synth, sm.offline_voice, sm.time.sleep = old
            sm._ONLINE_DOWN.update(until=0, upgraded=False)


class PictureTests(unittest.TestCase):
    def setUp(self):
        import ai_images
        self.ai = ai_images
        self.saved = (ai_images.find_sd_cli, ai_images.ai_ready, ai_images._run, ai_images.check_supported,
                      ai_images.LOW_MARK, ai_images.CACHE_DIR, ai_images.AI_DIR)
        d = tempfile.mkdtemp()
        ai_images.find_sd_cli = lambda: os.path.join(d, "sd-cli")
        ai_images.ai_ready = lambda: True
        ai_images.check_supported = lambda: None
        ai_images.LOW_MARK = os.path.join(d, "low.txt")
        ai_images.CACHE_DIR = os.path.join(d, "cache")
        ai_images.AI_DIR = d
        self.dir = d

    def tearDown(self):
        (self.ai.find_sd_cli, self.ai.ai_ready, self.ai._run, self.ai.check_supported,
         self.ai.LOW_MARK, self.ai.CACHE_DIR, self.ai.AI_DIR) = self.saved

    def test_crash_retries_in_low_memory_and_remembers(self):
        calls = []

        def fake_run(cmd, cwd, progress):
            calls.append(cmd)
            if "--vae-on-cpu" in cmd:
                open(cmd[cmd.index("-o") + 1], "wb").write(b"png")
                return 0, "ok"
            return 1, "[INFO] using VAE for encoding / decoding"
        self.ai._run = fake_run
        out = os.path.join(self.dir, "a.png")
        self.assertFalse(self.ai.generate_image("a red fox", out, "standard"))
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[1][calls[1].index("-W") + 1], "384")   # smaller picture on the retry
        self.assertTrue(self.ai.low_memory_remembered())
        calls.clear()
        self.ai.generate_image("a blue fox", os.path.join(self.dir, "b.png"), "standard")
        self.assertEqual(len(calls), 1)                                # goes straight to low memory now
        self.assertIn("--clip-on-cpu", calls[0])

    def test_failed_pictures_never_stop_the_video(self):
        self.ai._run = lambda cmd, cwd, progress: (1, "crash")
        warnings, state = [], {}
        say = lambda p, m: None
        for i in range(3):
            self.assertIsNone(sm.ai_visual(i, 3, {"narration": "x", "visual_query": "fox"}, "look", "standard",
                                           self.dir, say, 0, warnings, state))
        self.assertEqual(state["fails"], 2)          # the third scene didn't even try
        self.assertEqual(len(warnings), 2)

    def test_openverse_fallback(self):
        import http.server, threading, io
        from PIL import Image
        buf = io.BytesIO()
        Image.new("RGB", (600, 900), "red").save(buf, "JPEG")
        img = buf.getvalue()

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path.startswith("/v1/images/"):
                    body = json.dumps({"results": [{"id": "x1", "url": f"http://127.0.0.1:{srv.server_port}/p.jpg",
                                                    "width": 600, "height": 900}]}).encode()
                else:
                    body = img
                self.send_response(200)
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass
        srv = http.server.HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        os.environ["OPENVERSE_API_BASE"] = f"http://127.0.0.1:{srv.server_port}"
        try:
            used = set()
            kind, path = sm.openverse_image(["earth rotation"], used, self.dir, 0)
            self.assertEqual(kind, "image")
            self.assertTrue(os.path.getsize(path) > 0)
            self.assertIn(("ov", "x1"), used)
            self.assertIsNone(sm.openverse_image(["earth rotation"], used, self.dir, 1))   # never the same photo twice
        finally:
            del os.environ["OPENVERSE_API_BASE"]
            srv.shutdown()


class PlanDeleteTests(unittest.TestCase):
    def test_remove_from_plan(self):
        d = tempfile.mkdtemp()
        t = town.Town(d)
        t.record_video("whatif", {"name": "a.mp4", "title": "A"}, "A")
        t.record_video("whatif", {"name": "b.mp4", "title": "B"}, "B")
        self.assertTrue(t.remove_made("a.mp4"))
        self.assertFalse(t.remove_made("a.mp4"))
        self.assertEqual([m["name"] for m in town.Town(d).data["made"]], ["b.mp4"])   # saved


class CalmVoiceTests(unittest.TestCase):
    def test_voice_rate_combines_tone_and_speed(self):
        self.assertEqual(sm.voice_rate("+3%", "calm"), "-5%")
        self.assertEqual(sm.voice_rate("+0%", "normal"), "+0%")
        self.assertEqual(sm.voice_rate("-6%", "relaxed"), "-10%")
        self.assertEqual(sm.voice_rate("bad", "nope"), "-8%")

    def test_old_default_voice_moves_to_calm_one(self):
        import json as _json
        old = sm.SETTINGS_FILE
        sm.SETTINGS_FILE = os.path.join(tempfile.mkdtemp(), "settings.json")
        try:
            with open(sm.SETTINGS_FILE, "w") as f:
                _json.dump({"voice": "en-US-GuyNeural"}, f)
            self.assertEqual(sm.load_settings()["voice"], "en-US-AndrewNeural")
            with open(sm.SETTINGS_FILE, "w") as f:
                _json.dump({"voice": "en-US-GuyNeural", "voice_picked": True}, f)
            self.assertEqual(sm.load_settings()["voice"], "en-US-GuyNeural")   # your own choice is kept
        finally:
            sm.SETTINGS_FILE = old


class SmoothVideoTests(unittest.TestCase):
    def setUp(self):
        import ai_images
        self.ai = ai_images
        self.saved = (ai_images.find_sd_cli, ai_images.video_ready, ai_images._run, ai_images.check_supported,
                      ai_images.AI_DIR, ai_images.LOW_MARK)
        self.dir = tempfile.mkdtemp()
        ai_images.find_sd_cli = lambda: os.path.join(self.dir, "sd-cli")
        ai_images.video_ready = lambda: True
        ai_images.check_supported = lambda: None
        ai_images.AI_DIR = self.dir
        ai_images.LOW_MARK = os.path.join(self.dir, "low.txt")

    def tearDown(self):
        (self.ai.find_sd_cli, self.ai.video_ready, self.ai._run, self.ai.check_supported,
         self.ai.AI_DIR, self.ai.LOW_MARK) = self.saved

    def fake_frames(self, cmd, cwd, progress):
        import subprocess
        self.cmds.append(cmd)
        if "--clip-on-cpu" not in cmd:
            return 1, "out of memory"
        out = os.path.dirname(cmd[cmd.index("-o") + 1])
        subprocess.run([sm.FFMPEG, "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=480x832:r=16:d=1",
                        os.path.join(out, "clip_%02d.png")], check=True)
        return 0, "ok"

    def test_clip_retries_lighter_and_becomes_smooth_video(self):
        self.cmds = []
        self.ai._run = self.fake_frames
        warnings, state = [], {}
        kind, path = sm.ai_video_visual(0, 1, {"narration": "x", "image_prompt": "a fox running"}, "cinematic",
                                        self.dir, lambda p, m: None, 0, warnings, state)
        self.assertEqual(kind, "video")
        self.assertEqual(len(self.cmds), 2)
        self.assertIn("vid_gen", self.cmds[0])
        self.assertGreater(sm.audio_seconds(path), 2.5)   # slowed and looped forward-backward
        self.assertEqual(warnings, [])

    def test_failed_clip_falls_back(self):
        self.ai._run = lambda cmd, cwd, progress: (1, "crash")
        warnings, state = [], {}
        for i in range(3):
            self.assertIsNone(sm.ai_video_visual(i, 3, {"narration": "x"}, "look", self.dir, lambda p, m: None, 0,
                                                 warnings, state))
        self.assertEqual(state["video_fails"], 2)
        self.assertEqual(len(warnings), 2)


class IntroBadgeTests(unittest.TestCase):
    def test_no_button_by_default(self):
        self.assertEqual(sm.DEFAULT_SETTINGS["intro_badge"], "none")

class ClipStudioTests(unittest.TestCase):
    @staticmethod
    def words(n=120, gap=0.1):
        out, t = [], 0.5
        for i in range(n):
            w = f"word{i}" + ("." if i % 8 == 7 else "")
            out.append({"w": w, "s": round(t, 2), "e": round(t + 0.3, 2)})
            t += 0.3 + gap
        return out

    def test_sentences_split_on_punctuation_and_pauses(self):
        sents = clipper.sentences(self.words(40))
        self.assertEqual(len(sents), 5)
        self.assertTrue(sents[0]["text"].endswith("word7."))
        ws = self.words(4)
        ws[2]["s"] += 3
        self.assertEqual(len(clipper.sentences(ws)), 2)

    def test_clean_moments_fits_length_and_skips_junk(self):
        sents = clipper.sentences(self.words(200))   # sentences of about 3.2 seconds
        data = {"moments": [{"start": 2, "end": 2, "title": "Big claim", "score": "88"}, {"start": 999, "end": 3},
                            "junk", {"start": 0, "end": 60, "title": ""}]}
        ms = clipper.clean_moments(data, sents, 15, 30)
        self.assertEqual(len(ms), 2)
        for m in ms:
            length = sents[m["b"]]["e"] - sents[m["a"]]["s"]
            self.assertTrue(15 <= length <= 30, length)
        self.assertEqual((ms[0]["title"], ms[0]["score"]), ("Big claim", 88))
        self.assertTrue(ms[1]["title"])

    def test_find_moments_falls_back_without_ollama(self):
        meta = {"id": "abcdef0123", "duration": 90, "name": "x.mp4"}
        os.makedirs(clipper.SOURCE_DIR, exist_ok=True)
        with open(os.path.join(clipper.SOURCE_DIR, "abcdef0123.words-base.json"), "w") as f:
            json.dump({"words": self.words(200)}, f)

        def down(prompt, settings):
            raise clipper.ClipError("Couldn't reach Ollama.")
        ms, warn = clipper.find_moments(meta, sm.load_settings(), 3, "short", ask=down)
        self.assertTrue(ms and warn)
        spans = sorted((m["start"], m["end"]) for m in ms)
        for (a1, b1), (a2, b2) in zip(spans, spans[1:]):
            self.assertLess(min(b1, b2) - max(a1, a2), 0.3 * (b1 - a1))

        def good(prompt, settings):
            self.assertIn("[0]", prompt)
            return 'ok ```json {"moments": [{"start": 3, "end": 7, "title": "Hook", "caption": "c #a", "score": 90}]}```'
        ms, warn = clipper.find_moments(meta, sm.load_settings(), 1, "short", ask=good)
        self.assertEqual((len(ms), ms[0]["title"], warn), (1, "Hook", []))

    def test_camera_stays_calm_then_follows(self):
        keys = clipper.plan_camera([0.3] * 6 + [None, 0.35, 0.8, 0.8, 0.8])
        self.assertEqual(keys[0], (0.0, 0.3))
        self.assertEqual(len(keys), 2)
        self.assertAlmostEqual(keys[1][1], 0.8)
        self.assertEqual(clipper.plan_camera([None, None]), [(0.0, 0.5)])
        expr = clipper.crop_x_expr(keys, 1920, 606)
        self.assertTrue(expr.startswith("273+("))
        self.assertIn("clip((t-", expr)
        self.assertEqual(clipper.crop_x_expr([(0.0, 0.0)], 1920, 606), "0")

    def test_choose_layout(self):
        self.assertEqual(clipper.choose_layout("auto", None), "fit")
        self.assertEqual(clipper.choose_layout("auto", [0.5, 0.5, None]), "face")
        self.assertEqual(clipper.choose_layout("auto", [None] * 9 + [0.5]), "fit")
        self.assertEqual(clipper.choose_layout("face", [None]), "center")
        self.assertEqual(clipper.choose_layout("center", None), "center")

    def test_links_resolve_and_app_links_are_refused(self):
        self.assertEqual(clipper.resolve_link("https://drive.google.com/file/d/1AbCdEfGhIjKl/view?usp=sharing")[0],
                         "https://drive.usercontent.google.com/download?id=1AbCdEfGhIjKl&export=download&confirm=t")
        self.assertIn("dl=1", clipper.resolve_link("https://www.dropbox.com/scl/fi/a/ep.mp4?rlkey=z&dl=0")[0])
        self.assertEqual(clipper.resolve_link(" https://example.com/ep.mp4 "), ("https://example.com/ep.mp4", "direct"))
        for bad in ("https://www.youtube.com/watch?v=1", "https://youtu.be/1", "https://vm.tiktok.com/x",
                    "https://www.instagram.com/reel/x", "ftp://example.com/a.mp4", "not a link"):
            with self.assertRaises(clipper.ClipError):
                clipper.resolve_link(bad)

    def test_source_ids_are_checked(self):
        self.assertFalse(clipper.id_ok("../../etc"))
        self.assertIsNone(clipper.load_source("../x"))
        self.assertTrue(clipper.id_ok("abcdef0123"))

    def test_caption_track_covers_the_clip(self):
        d = tempfile.mkdtemp()
        listfile = clipper.caption_track(self.words(30), 2.0, 9.0, d)
        with open(listfile) as f:
            text = f.read()
        total = sum(float(x) for x in re.findall(r"duration ([0-9.]+)", text))
        self.assertAlmostEqual(total, 7.0, places=2)


if __name__ == "__main__":
    unittest.main()


class ShapeDropTests(unittest.TestCase):
    def test_batch_has_variety(self):
        specs = shapedrop.plan_batch(len(shapedrop.SHAPES), seed=7)
        self.assertEqual(len({s["shape"] for s in specs}), len(shapedrop.SHAPES))   # no repeats in a full deck
        self.assertGreater(len({s["palette"] for s in specs}), 5)
        for s in specs:
            self.assertIn(s["shape"], shapedrop.SHAPES)
            self.assertIn(s["palette"], shapedrop.PALETTES)

    def test_batch_respects_choices_and_limits(self):
        specs = shapedrop.plan_batch(99, ["torus", "nope"], ["teal"], seed=1)
        self.assertEqual(len(specs), 30)
        self.assertEqual({s["shape"] for s in specs}, {"torus"})
        self.assertEqual(len(shapedrop.plan_batch(0, seed=1)), 1)

    def test_job_timing_matches_reference(self):
        spec = shapedrop.plan_batch(1, seed=3)[0]
        job = shapedrop.job_for(spec, "hd", "/tmp/x", "cycles")
        self.assertEqual((job["width"], job["height"]), (1080, 1920))
        self.assertEqual(job["end"], int(shapedrop.LENGTH * sm.FPS))
        self.assertEqual(len(job["starts"]), len(job["levels"]))
        self.assertEqual(job["starts"], sorted(job["starts"]))
        self.assertEqual([c * c for c in job["levels"]], [4, 16, 64, 256, 1024])
        self.assertNotIn("name", job["palette"])

    def test_caption_and_label(self):
        title, caption = shapedrop.caption_for({"shape": "heart"})
        self.assertIn("heart", title)
        self.assertIn("#", caption)
        path = os.path.join(tempfile.mkdtemp(), "l.png")
        shapedrop.render_label("64 Faces", path, 1080)
        self.assertTrue(os.path.getsize(path) > 0)
