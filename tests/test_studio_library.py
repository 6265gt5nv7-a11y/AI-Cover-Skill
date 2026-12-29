"""Use the web Python. All changes and removals run inside a temporary workspace."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
try:
    import studio_library as lib
except ModuleNotFoundError as exc:
    if exc.name not in ("fastapi", "pydantic"):
        raise
    lib = None

BASE, CHILD, OTHER, SONG = [str(n)*32 for n in range(1, 5)]


@unittest.skipIf(lib is None, "Run with the studio web Python")
class Library(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / SONG).mkdir()
        (self.root / SONG / "song.json").write_text("{}")
        self.make(BASE)
        self.make(CHILD, parent=BASE, inst=BASE + "/mix/inst.wav")
        self.make(OTHER)

    def make(self, key, **extras):
        folder = self.root / key
        folder.mkdir(exist_ok=True)
        row = dict(id=key, created=int(key[0]), song=SONG, name="demo.wav",
                   voice="quill", audio=key + "/master.wav", **extras)
        (folder / "result.json").write_text(json.dumps(row))
        (folder / "master.wav").write_bytes(b"test")

    def change(self, action, *ids, **kw):
        return lib.change(self.root, lib.Change(action=action, ids=list(ids), **kw))

    def active(self):
        return {r["id"]: r for r in lib.history(self.root)}

    def test_old_history_rename_and_favorite(self):
        original = (self.root / BASE / "result.json").read_bytes()
        self.assertEqual(list(self.active()), [OTHER, CHILD, BASE])
        self.change("rename", BASE, title="  第二版  ")
        self.change("favorite", BASE, OTHER)
        rows = self.active()
        self.assertEqual(rows[BASE]["title"], "第二版")
        self.assertEqual(rows[BASE]["name"], "demo.wav")
        self.assertTrue(rows[OTHER]["favorite"])
        self.assertNotIn("audio", rows[BASE])
        self.assertEqual((self.root / BASE / "result.json").read_bytes(), original)
        self.change("rename", BASE, title="")
        self.change("unfavorite", BASE)
        self.assertFalse(self.active()[BASE]["title"])
        self.assertFalse(self.active()[BASE]["favorite"])

    def test_trash_and_restore_reconnect_parent(self):
        self.change("favorite", BASE)
        self.change("trash", BASE, OTHER)
        self.assertEqual(list(self.active()), [CHILD])
        self.assertIsNone(self.active()[CHILD]["parent"])
        self.assertEqual(len(lib.history(self.root, True)), 3)
        self.assertTrue((self.root / BASE / "master.wav").exists())
        self.change("restore", BASE, OTHER)
        self.assertEqual(self.active()[CHILD]["parent"], BASE)
        self.assertTrue(self.active()[BASE]["favorite"])

    def test_block_active_and_trashed_dependents_before_any_removal(self):
        self.change("trash", BASE, OTHER)
        for _ in range(2):
            with self.assertRaises(lib.HTTPException):
                self.change("purge", BASE, OTHER, permanent=True)
            self.assertTrue((self.root / OTHER).exists())
            if CHILD in self.active():
                self.change("trash", CHILD)
        self.change("purge", BASE, CHILD, permanent=True)
        self.assertFalse((self.root / BASE).exists())
        self.assertFalse((self.root / CHILD).exists())
        self.assertTrue((self.root / SONG / "song.json").exists())

    def test_shared_track_without_parent_link(self):
        self.make(CHILD, lead=BASE + r"\edit\lead.wav")
        self.change("trash", BASE)
        with self.assertRaises(lib.HTTPException):
            self.change("purge", BASE, permanent=True)

    def test_confirm_and_protect_uploads(self):
        with self.assertRaises(lib.HTTPException):
            self.change("purge", OTHER, permanent=True)
        self.change("trash", OTHER)
        with self.assertRaises(lib.HTTPException):
            self.change("purge", OTHER)
        self.make(SONG)
        self.change("trash", SONG)
        with self.assertRaises(lib.HTTPException):
            self.change("purge", SONG, permanent=True)
        self.assertTrue((self.root / SONG).exists())

    def test_reject_invalid_or_stale_batch(self):
        for invalid in ("../", "x"*32, "f"*32):
            with self.assertRaises(lib.HTTPException):
                self.change("trash", OTHER, invalid)
            self.assertIn(OTHER, self.active())
        self.change("trash", OTHER)
        with self.assertRaises(lib.HTTPException):
            self.change("trash", OTHER, BASE)
        self.assertIn(BASE, self.active())

    def test_failure_keeps_dependency(self):
        self.change("trash", BASE, CHILD)
        with patch.object(lib.shutil, "rmtree", side_effect=PermissionError) as remove:
            with self.assertRaises(lib.HTTPException):
                self.change("purge", BASE, CHILD, permanent=True)
            remove.assert_called_once_with(self.root / CHILD)


if __name__ == "__main__":
    unittest.main()
