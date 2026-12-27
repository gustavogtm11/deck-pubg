import tempfile
import unittest
from pathlib import Path

from deck_schema import DeckConfig, DeckPage, DeckButton, starter_config
from storage import DeckStorage


class DeckStorageTests(unittest.TestCase):
    def test_creates_starter_deck_and_persists_it(self):
        with tempfile.TemporaryDirectory() as directory:
            store = DeckStorage(Path(directory) / "deck.sqlite3")
            first = store.load()
            self.assertEqual(first.schema_version, 1)
            self.assertEqual(len(first.profiles), 2)
            self.assertEqual(first.profiles[0].name, "PUBG")
            self.assertEqual(first.profiles[0].pages[0].columns, 4)
            self.assertEqual(first.profiles[0].pages[0].rows, 3)
            reloaded = DeckStorage(Path(directory) / "deck.sqlite3").load()
            self.assertEqual(reloaded.model_dump(), first.model_dump())

    def test_save_increments_revision(self):
        with tempfile.TemporaryDirectory() as directory:
            store = DeckStorage(Path(directory) / "deck.sqlite3")
            initial = store.load()
            updated = store.save(initial.model_copy(update={"theme": "cyber"}))
            self.assertEqual(updated.revision, initial.revision + 1)
            self.assertEqual(store.load().theme, "cyber")

    def test_rejects_unknown_action_type(self):
        raw = starter_config().model_dump()
        raw["profiles"][0]["pages"][0]["buttons"][0]["action"]["type"] = "run_arbitrary_shell"
        with self.assertRaises(ValueError):
            DeckConfig.model_validate(raw)

    def test_rejects_button_outside_configured_grid(self):
        with self.assertRaises(ValueError):
            DeckPage(columns=3, rows=2, buttons=[
                DeckButton(label="Fora da grade", x=2, y=0, width=2, height=1)
            ])

    def test_accepts_custom_rows_and_columns(self):
        page = DeckPage(columns=6, rows=5, buttons=[
            DeckButton(label="Atalho", x=5, y=4, width=1, height=1)
        ])
        self.assertEqual((page.columns, page.rows), (6, 5))


if __name__ == "__main__":
    unittest.main()
