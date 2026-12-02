"""Finite State Machine (FSM) for the PetPet desktop dog."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from pathlib import Path
from typing import List, Optional


class DogState(Enum):
    IDLE = auto()
    ROAM = auto()
    RUN_TO_FILE = auto()
    SNIFF_CONFIRM = auto()
    CHOMP = auto()
    BURP = auto()


@dataclass
class PendingMeal:
    """Represents a file queued for the dog to eat."""

    file_path: Path
    target_x: int
    target_y: int
    total_bites: int
    flavor_comment: str
    bites_taken: int = 0

    @property
    def is_finished(self) -> bool:
        return self.bites_taken >= self.total_bites

    @property
    def progress(self) -> float:
        if self.total_bites <= 0:
            return 1.0
        return min(1.0, self.bites_taken / self.total_bites)


@dataclass
class PetStateMachine:
    """Manages dog states, meal queue, and safe transitions."""

    state: DogState = DogState.IDLE
    current_meal: Optional[PendingMeal] = None
    meal_queue: List[PendingMeal] = field(default_factory=list)
    require_confirm: bool = True

    def enqueue_meal(self, meal: PendingMeal) -> bool:
        """Add a file meal to the queue; start running if currently idle/roaming."""
        self.meal_queue.append(meal)
        if self.state in (DogState.IDLE, DogState.ROAM) and self.current_meal is None:
            return self.start_next_meal()
        return False

    def start_next_meal(self) -> bool:
        """Pop the next queued meal and transition to RUN_TO_FILE."""
        if not self.meal_queue:
            self.current_meal = None
            self.state = DogState.IDLE
            return False
        self.current_meal = self.meal_queue.pop(0)
        self.state = DogState.RUN_TO_FILE
        return True

    def arrive_at_file(self) -> DogState:
        """Called when the dog reaches the food icon position."""
        if self.current_meal is None:
            self.state = DogState.IDLE
            return self.state
        if self.require_confirm:
            self.state = DogState.SNIFF_CONFIRM
        else:
            self.state = DogState.CHOMP
        return self.state

    def confirm_eat(self) -> bool:
        """User confirmed eating the current file."""
        if self.state == DogState.SNIFF_CONFIRM and self.current_meal is not None:
            self.state = DogState.CHOMP
            return True
        return False

    def cancel_current_meal(self) -> Optional[PendingMeal]:
        """Cancel during confirmation or spit out mid-chomp before final deletion."""
        if self.state in (DogState.RUN_TO_FILE, DogState.SNIFF_CONFIRM, DogState.CHOMP):
            cancelled = self.current_meal
            self.current_meal = None
            if self.meal_queue:
                self.start_next_meal()
            else:
                self.state = DogState.IDLE
            return cancelled
        return None

    def take_bite(self) -> tuple[bool, Optional[PendingMeal]]:
        """Advance chomping by one bite.

        Returns:
            (finished, meal): finished is True when the last bite completes
            and the file should now be moved to the system Recycle Bin.
        """
        if self.state != DogState.CHOMP or self.current_meal is None:
            return False, None

        self.current_meal.bites_taken += 1
        if self.current_meal.is_finished:
            finished_meal = self.current_meal
            self.state = DogState.BURP
            return True, finished_meal
        return False, self.current_meal

    def finish_burp(self) -> DogState:
        """Finish celebrating/burping and either eat the next queued file or idle."""
        self.current_meal = None
        if self.meal_queue:
            self.start_next_meal()
        else:
            self.state = DogState.IDLE
        return self.state

    def set_roam(self) -> None:
        if self.state == DogState.IDLE:
            self.state = DogState.ROAM

    def set_idle(self) -> None:
        if self.state == DogState.ROAM:
            self.state = DogState.IDLE
