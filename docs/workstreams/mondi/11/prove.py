"""Prove sintetiche. Eseguire con Python 3.11+ da questa cartella."""
from copy import deepcopy
from dataclasses import replace
from decimal import Decimal as D
from unittest import TestCase, main

from modello import Lab, Source, Stop, View, World, fortnight, template, reschedule, replace_future


class Peso(TestCase):
    def setUp(self):
        self.m = template("Benessere", [("p", "peso", "valore"), ("q", "peso", "curva")])
        self.m.worlds["b"] = World("Corsa", {"r": {}}, "r")
        self.m.sources["peso"].observations["lun"] = D("72.4")

    def test_P01(self):
        """Un solo slot alimenta due viste del modello."""
        self.assertEqual(len(self.m.sources), 1)
        self.assertEqual(self.m.links(self.m.worlds["w"]), {"peso"})

    def test_P02(self):
        """Un nuovo modello parte senza storico, anche se usa lo stesso nome."""
        other = template("Benessere", [("p", "peso", "valore")])
        self.assertFalse(other.sources["peso"].observations)

    def test_P03(self):
        """Duplica pagina, modifica periodo sulla copia e conserva la fonte."""
        self.m.duplicate("w", 1, "q", "z")
        w = self.m.worlds["w"]
        w.pages["z"]["z/view-1"].period = "month"
        self.assertEqual(w.pages["q"]["view-1"].period, "week")
        self.assertEqual(len(self.m.sources), 1)

    def test_P04(self):
        """Eliminare il Mondo di origine conserva il dato nel secondo."""
        self.m.add("b", 1, "r", "v", View("peso", "valore"))
        self.m.remove(self.m.impact("w"))
        self.assertEqual(self.m.links(self.m.worlds["b"]), {"peso"})
        self.assertEqual(self.m.resolve("peso").observations["lun"], D("72.4"))
        self.assertFalse(self.m.library())

    def test_P05(self):
        """Dopo l’ultimo riferimento si può ricollegare la serie locale."""
        self.m.remove(self.m.impact("w"))
        self.assertEqual(self.m.library(), {"peso"})
        self.m.add("b", 1, "r", "v", View("peso", "valore"))
        self.assertFalse(self.m.library())
        self.assertEqual(len(self.m.sources["peso"].observations), 1)

    def test_P06(self):
        """Una revoca impedisce di ritrovare la serie locale."""
        self.m.remove(self.m.impact("w"))
        self.m.sources["peso"].allowed = False
        self.assertFalse(self.m.library())
        with self.assertRaisesRegex(Stop, "unavailable"):
            self.m.add("b", 1, "r", "v", View("peso", "valore"))

    def test_P07(self):
        """Un collegamento concorrente invalida il riepilogo di eliminazione."""
        old = self.m.impact("w")
        self.m.add("b", 1, "r", "linked", View("peso", "curva"))
        with self.assertRaisesRegex(Stop, "review"):
            self.m.remove(old)
        self.assertIn("w", self.m.worlds)

    def test_P08(self):
        """Un nuovo valore invalida un impatto calcolato prima della modifica."""
        old = self.m.impact("w")
        self.m.correct("peso", 1, "lun", D("72.8"), "op")
        with self.assertRaisesRegex(Stop, "review"):
            self.m.remove(old)

    def test_P09(self):
        """Un Mondo archiviato conserva riferimenti e blocca modifiche."""
        self.m.commit("w", 1, lambda w: setattr(w, "archived", True))
        self.assertFalse(self.m.library())
        with self.assertRaisesRegex(Stop, "archived"):
            self.m.duplicate("w", 2, "p", "new")

    def test_P10(self):
        """Rimuovere la pagina iniziale senza sostituzione fallisce atomicamente."""
        old = deepcopy(self.m)
        with self.assertRaisesRegex(Stop, "landing"):
            self.m.commit("w", 1, lambda w: w.pages.pop("p"))
        self.assertEqual(old, self.m)

    def test_P11(self):
        """L’ultima pagina resta disponibile anche se vuota."""
        with self.assertRaisesRegex(Stop, "landing"):
            self.m.commit("b", 1, lambda w: w.pages.clear())
        self.assertEqual(self.m.worlds["b"].pages, {"r": {}})

    def test_P12(self):
        """Spostamento fra Mondi mantiene identità e avanza due revisioni."""
        self.m.move("w", 1, "q", "view-1", "b", 1, "r")
        self.assertIn("view-1", self.m.worlds["b"].pages["r"])
        self.assertFalse(self.m.worlds["w"].pages["q"])
        self.assertEqual([x.rev for x in self.m.worlds.values()], [2, 2])

    def test_P13(self):
        """La revisione superata del destinatario non svuota l’origine."""
        old = deepcopy(self.m)
        with self.assertRaisesRegex(Stop, "stale"):
            self.m.move("w", 1, "q", "view-1", "b", 0, "r")
        self.assertEqual(old, self.m)

    def test_P14(self):
        """Un ID di vista già in uso blocca il secondo inserimento."""
        with self.assertRaisesRegex(Stop, "view_id"):
            self.m.add("b", 1, "r", "view-1", View("peso", "valore"))
        self.assertEqual(self.m.worlds["b"].rev, 1)

    def test_P15(self):
        """Una revoca dopo l’anteprima impedisce il riuso della conferma."""
        preview = self.m.impact("w")
        self.m.sources["peso"].allowed = False
        with self.assertRaisesRegex(Stop, "unavailable"):
            self.m.remove(preview)

    def test_P16(self):
        """Bloccare un tentativo di copiare un record di un altro soggetto."""
        self.m.sources["peso"].subject = "other"
        with self.assertRaisesRegex(Stop, "unavailable"):
            self.m.duplicate("w", 1, "q", "z")


class Corsa(TestCase):
    def setUp(self):
        self.m = Lab({"a": World("Corsa", {"p":{"v":View("km","ring")}}, "p"),
                      "b": World("Salute", {"q":{"u":View("subset","line")}}, "q")},
                     {"km": Source("temporal", "demo", "km", {"1":D(5),"2":D(6),"3":D("7.5")}),
                      "subset": Source("temporal", "demo", "km", {"1":D(5)})})

    def test_C01(self):
        """Le proiezioni sovrapposte non raddoppiano una sessione."""
        self.assertEqual(self.m.distance(["a","b"]), D("18.5"))

    def test_C02(self):
        """Correzione, rilettura e rapporto su 25 km."""
        self.m.correct("km", 1, "2", D("6.5"), "op")
        self.assertEqual(self.m.distance(["a","b"]) * 100 / 25, D(76))

    def test_C03(self):
        """Ritento identico dopo risposta persa, senza seconda scrittura."""
        self.m.correct("km", 1, "2", D("6.5"), "op")
        self.assertEqual(self.m.correct("km", 1, "2", D("6.5"), "op"), "already")
        self.assertEqual(self.m.sources["km"].rev, 2)

    def test_C04(self):
        """La stessa chiave non può correggere un altro valore."""
        self.m.correct("km", 1, "2", D("6.5"), "op")
        with self.assertRaisesRegex(Stop, "key_conflict"):
            self.m.correct("km", 1, "2", D(9), "op")

    def test_C05(self):
        """Dopo la revoca il totale composto e la ricevuta non sono accessibili."""
        self.m.correct("km", 1, "2", D("6.5"), "op")
        self.m.sources["km"].allowed = False
        with self.assertRaisesRegex(Stop, "unavailable"):
            self.m.distance(["a","b"])
        with self.assertRaisesRegex(Stop, "unavailable"):
            self.m.correct("km", 1, "2", D("6.5"), "op")

    def test_C06(self):
        """Una discrepanza fra due letture della stessa corsa ferma il totale."""
        self.m.sources["subset"].observations["1"] = D(6)
        with self.assertRaisesRegex(Stop, "conflict"):
            self.m.distance(["a","b"])

    def test_C07(self):
        """Una fonte di Temporal non diventa una serie locale dopo lo scollegamento."""
        self.m.remove(self.m.impact("a"))
        self.assertFalse(self.m.library())
        self.assertIn("km", self.m.sources)

    def test_C08(self):
        """Nessun dato è diverso da una corsa di zero km."""
        self.m.sources["km"].observations.clear()
        self.assertIsNone(self.m.distance(["a"]))
        self.m.sources["km"].observations["x"] = D(0)
        self.assertEqual(self.m.distance(["a"]), D(0))

    def test_C09(self):
        """La somma non mescola grandezze incompatibili."""
        self.m.sources["subset"].unit = "kg"
        with self.assertRaisesRegex(Stop, "metric"):
            self.m.distance(["a","b"])


class Pasti(TestCase):
    def setUp(self):
        self.p = fortnight()

    def test_A01(self):
        """Tre pasti per quattordici giorni con ID distinti."""
        self.assertEqual(len({x.occurrence for x in self.p.values()}), 42)

    def test_A02(self):
        """Un pasto spostato nello stesso giorno di un altro conserva l’identità."""
        old = self.p["2-noon"]
        self.p = reschedule(self.p, old.occurrence, 3)
        self.assertEqual(sum(v.scheduled_day == 3 for v in self.p.values()), 4)
        self.assertEqual(self.p["2-noon"].occurrence, "2-noon")

    def test_A03(self):
        """Una variante e un pasto saltato sopravvivono al nuovo piano futuro."""
        self.p["2-noon"] = replace(self.p["2-noon"], actual_g=75, status="done")
        self.p["3-noon"] = replace(self.p["3-noon"], status="skipped")
        updated = replace_future(self.p, 8, 90)
        self.assertEqual((updated["2-noon"].expected_g, updated["2-noon"].actual_g), (80,75))
        self.assertEqual(updated["3-noon"].status, "skipped")
        self.assertEqual(updated["8-noon"].expected_g, 90)
        self.assertEqual(sum(v.plan_revision == 2 for v in updated.values()), 21)

    def test_A04(self):
        """Una dipendenza futura blocca la rimozione silenziosa."""
        m = template("Piano", [("p", "meal", "slot")])
        m.future["w"] = tuple(self.p)
        with self.assertRaisesRegex(Stop, "resolve_future"):
            m.remove(m.impact("w"))
        self.assertIn("w", m.worlds)

    def test_A05(self):
        """Pianificato non significa consumato né saltato."""
        self.assertTrue(all(v.status == "unknown" and v.actual_g is None for v in self.p.values()))


if __name__ == "__main__":
    main(verbosity=2)

