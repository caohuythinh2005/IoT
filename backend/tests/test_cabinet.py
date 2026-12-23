"""Cabinet layout validation and persistence."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.db.session import Base
from app.services import cabinet


def setUpModule():
    """Four compartments unless a case says otherwise, whatever config/cabinet.json says."""
    patcher = mock.patch.object(settings, "TOTAL_SLOTS", 4)
    patcher.start()
    unittest.addModuleCleanup(patcher.stop)


def layout(**overrides):
    base = dict(name="Test", rows=2, columns=2, control_column="right",
                compartments=[dict(slot_id=i + 1, row=i // 2, col=i % 2, width_mm=195,
                                   height_mm=362.5, depth_mm=385) for i in range(4)])
    base.update(overrides)
    return base


class CabinetLayoutTests(unittest.TestCase):
    def test_default_is_the_four_compartment_variant(self):
        default = cabinet.default_layout()
        self.assertEqual((default.rows, default.columns, len(default.compartments)), (2, 2, 4))

    def test_default_and_saved_layouts_follow_the_configured_count(self):
        with tempfile.TemporaryDirectory() as folder:
            engine = create_engine("sqlite:///" + (Path(folder) / "t.db").as_posix())
            Base.metadata.create_all(bind=engine)
            db = sessionmaker(bind=engine)()
            try:
                cabinet.save(db, cabinet.CabinetLayout(**layout()), "admin")
                with mock.patch.object(settings, "TOTAL_SLOTS", 1):
                    loaded = cabinet.load(db)
                    self.assertEqual((loaded.variant, loaded.max_compartments, cabinet.slot_ids(db)),
                                     ("demo-mini-1-ngan", 1, [1]))
            finally:
                db.close()
                engine.dispose()

    def test_valid_layout_accepted(self):
        self.assertEqual(len(cabinet.CabinetLayout(**layout()).compartments), 4)

    def test_single_compartment_spanning_cells(self):
        one = layout(rows=1, columns=1, compartments=[dict(slot_id=1, row=0, col=0, width_mm=195,
                                                           height_mm=390, depth_mm=390)])
        self.assertEqual(cabinet.CabinetLayout(**one).compartments[0].slot_id, 1)

    def test_rejects_duplicates_overlap_outside_and_unknown_slots(self):
        cases = []
        dup = layout(); dup["compartments"][1]["slot_id"] = 1; cases.append(dup)
        overlap = layout(); overlap["compartments"][0]["col_span"] = 2; cases.append(overlap)
        outside = layout(); outside["compartments"][3]["row"] = 2; cases.append(outside)
        unknown = layout(); unknown["compartments"][3]["slot_id"] = 9; cases.append(unknown)
        for case in cases:
            with self.assertRaises(ValidationError):
                cabinet.CabinetLayout(**case)

    def test_save_and_load_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            engine = create_engine("sqlite:///" + (Path(folder) / "t.db").as_posix())
            Base.metadata.create_all(bind=engine)
            db = sessionmaker(bind=engine)()
            try:
                self.assertEqual(cabinet.load(db).variant, "tu-4-ngan")
                one = cabinet.CabinetLayout(**layout(name="Demo", rows=1, columns=1, compartments=[
                    dict(slot_id=1, row=0, col=0, width_mm=195, height_mm=390, depth_mm=390)]))
                saved = cabinet.save(db, one, "admin")
                self.assertEqual((saved.name, saved.updated_by), ("Demo", "admin"))
                self.assertEqual(cabinet.slot_ids(db), [1])
            finally:
                db.close()
                engine.dispose()


if __name__ == "__main__":
    unittest.main()
