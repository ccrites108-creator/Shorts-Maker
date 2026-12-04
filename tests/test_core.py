"""Offline tests: no network, no Ollama. Run with:  python -m unittest discover tests"""
import os, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SHORTS_SETTINGS_DIR", tempfile.mkdtemp())

import shop  # noqa: E402
import story  # noqa: E402
import shorts_maker as sm  # noqa: E402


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


if __name__ == "__main__":
    unittest.main()
