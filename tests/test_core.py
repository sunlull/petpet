"""Unit tests for PetPet core state machine and file taste logic."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from core.file_ops import analyze_file_taste
from core.state_machine import DogState, PendingMeal, PetStateMachine


class TestPetStateMachine(unittest.TestCase):
    def _make_meal(self, name: str = "demo.txt", bites: int = 3) -> PendingMeal:
        return PendingMeal(
            file_path=Path(name),
            target_x=400,
            target_y=300,
            total_bites=bites,
            flavor_comment="嘎嘣脆！",
        )

    def test_confirm_and_eat_flow(self) -> None:
        fsm = PetStateMachine(require_confirm=True)
        self.assertEqual(fsm.state, DogState.IDLE)

        started = fsm.enqueue_meal(self._make_meal(bites=3))
        self.assertTrue(started)
        self.assertEqual(fsm.state, DogState.RUN_TO_FILE)

        self.assertEqual(fsm.arrive_at_file(), DogState.SNIFF_CONFIRM)
        self.assertTrue(fsm.confirm_eat())
        self.assertEqual(fsm.state, DogState.CHOMP)

        finished, meal = fsm.take_bite()
        self.assertFalse(finished)
        self.assertEqual(meal.bites_taken, 1)

        finished, _ = fsm.take_bite()
        self.assertFalse(finished)

        finished, meal = fsm.take_bite()
        self.assertTrue(finished)
        self.assertEqual(fsm.state, DogState.BURP)
        self.assertEqual(meal.progress, 1.0)

        self.assertEqual(fsm.finish_burp(), DogState.IDLE)

    def test_spit_out_cancel_mid_chomp(self) -> None:
        fsm = PetStateMachine(require_confirm=False)
        fsm.enqueue_meal(self._make_meal("a.pdf", bites=4))
        self.assertEqual(fsm.arrive_at_file(), DogState.CHOMP)

        fsm.take_bite()
        cancelled = fsm.cancel_current_meal()
        self.assertIsNotNone(cancelled)
        self.assertEqual(cancelled.file_path.name, "a.pdf")
        self.assertEqual(fsm.state, DogState.IDLE)

    def test_queued_meals_advance_after_burp(self) -> None:
        fsm = PetStateMachine(require_confirm=False)
        fsm.enqueue_meal(self._make_meal("first.txt", bites=1))
        fsm.enqueue_meal(self._make_meal("second.zip", bites=2))

        fsm.arrive_at_file()
        finished, _ = fsm.take_bite()
        self.assertTrue(finished)
        self.assertEqual(fsm.finish_burp(), DogState.RUN_TO_FILE)
        self.assertEqual(fsm.current_meal.file_path.name, "second.zip")


class TestFileTaste(unittest.TestCase):
    def test_analyze_small_txt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "note.txt"
            p.write_text("hello", encoding="utf-8")
            taste = analyze_file_taste(p)
            self.assertEqual(taste.bites, 3)
            self.assertIn("饼干", taste.comment)


if __name__ == "__main__":
    unittest.main()
