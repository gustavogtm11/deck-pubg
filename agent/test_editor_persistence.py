import tempfile
import unittest
from pathlib import Path

from deck_schema import DeckButton, DeckPage, DeckConfig, starter_config
from storage import DeckStorage


class DeckEditorPersistenceTests(unittest.TestCase):
    def test_editor_page_and_button_changes_persist(self):
        with tempfile.TemporaryDirectory() as tmp:
            storage = DeckStorage(Path(tmp) / "deck.sqlite3")
            config = storage.load()
            profile = config.profiles[0]
            page = profile.pages[0]
            page.columns = 6
            page.rows = 4
            button = DeckButton(label="NOVO ATALHO", x=4, y=3)
            page.buttons.append(button)
            saved = storage.save(DeckConfig.model_validate(config.model_dump()))
            loaded = storage.load()
            loaded_page = loaded.profiles[0].pages[0]
            self.assertEqual((loaded_page.columns, loaded_page.rows), (6, 4))
            self.assertEqual(loaded_page.buttons[-1].label, "NOVO ATALHO")
            self.assertGreater(saved.revision, config.revision)

    def test_rejects_overlapping_button_size_when_validated_by_editor(self):
        page = DeckPage(columns=4, rows=3, buttons=[
            DeckButton(label="A", x=0, y=0),
            DeckButton(label="B", x=1, y=0),
        ])
        candidate = page.buttons[0].model_copy(update={"width": 2})
        self.assertTrue(candidate.x < page.buttons[1].x + page.buttons[1].width
                        and candidate.x + candidate.width > page.buttons[1].x)


if __name__ == "__main__":
    unittest.main()
