import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from plan_publicacion import plan


class PlannerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for d in ("assets/learning", "Scripts", "soluciones_cifradas"):
            (self.root / d).mkdir(parents=True)
        self.manifest = {"sesiones": {
            str(n): {"fecha": date, "solucion": {"modo": "programada", "publicar": hour, "zona": "America/Bogota"}}
            for n, date, hour in [(7, "2026-09-01", "20:15"), (10, "2026-09-08", "20:00"), (13, "2026-09-08", "20:05"), (15, "2026-09-09", "20:00")]
        }}
        self.save()
        for n in (7, 10, 13, 15):
            (self.root / f"soluciones_cifradas/S{n}.sql.enc").write_bytes(b"fixture-not-real-ciphertext")

    def save(self):
        (self.root / "assets/learning/learning-plan.json").write_text(json.dumps(self.manifest))

    def check(self, date="2026-09-08T20:06", event="schedule", session="", publish=False):
        return plan(self.root, datetime.fromisoformat(date).replace(tzinfo=ZoneInfo("America/Bogota")), event, session, publish)

    def test_schedule_multiple_due(self):
        rows, selected = self.check()
        self.assertEqual(selected, ["10", "13"])
        self.assertEqual(rows[0]["status"], "vencida_requiere_aprobacion")

    def test_never_early(self):
        self.assertEqual(self.check("2026-09-08T19:59")[1], [])
        with self.assertRaises(ValueError):
            self.check(event="workflow_dispatch", session="15", publish=True)

    def test_overdue_preview_and_manual(self):
        self.assertEqual(self.check("2026-12-20T20:00")[1], [])
        self.assertEqual(self.check(event="workflow_dispatch", session="7")[1], [])
        self.assertEqual(self.check(event="workflow_dispatch", session="7", publish=True)[1], ["7"])

    def test_blocked_assets(self):
        (self.root / "soluciones_cifradas/S10.sql.enc").unlink()
        rows, selected = self.check()
        self.assertEqual(rows[1]["status"], "bloqueada_sin_cifrado")
        self.assertEqual(selected, ["13"])
        with self.assertRaises(ValueError):
            self.check(event="workflow_dispatch", session="10", publish=True)

    def test_repeat_is_noop_for_published(self):
        (self.root / "Scripts/S10-solucion.sql").write_text("fixture")
        self.assertEqual(self.check()[1], ["13"])
        self.assertEqual(self.check(event="workflow_dispatch", session="10", publish=True)[1], [])

    def test_invalid_manual(self):
        for session in ("", "07", "../7", "7'\n", "99", "7; echo oops"):
            with self.subTest(session=session), self.assertRaises(ValueError):
                self.check(event="workflow_dispatch", session=session, publish=True)

    def test_invalid_plan(self):
        self.manifest["sesiones"]["10"]["solucion"]["publicar"] = "19:59"
        self.save()
        with self.assertRaises(ValueError):
            self.check()

    def test_empty_destination_not_overwritten(self):
        (self.root / "Scripts/S10-solucion.sql").touch()
        rows, selected = self.check()
        self.assertEqual(rows[1]["status"], "destino_invalido")
        self.assertEqual(selected, ["13"])


if __name__ == "__main__":
    unittest.main()
