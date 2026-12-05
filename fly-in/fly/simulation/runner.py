"""Turn loop and rerun logic."""

from __future__ import annotations

from models import SimulationStep

from .base import SimulationBase


class RunnerMixin(SimulationBase):
    """Mixin methods for Simulation."""

    def _run_turn(self, turn: int) -> SimulationStep:
        """Advance the simulation by one turn, recovering from stalls.

        A frozen world and a capacity conflict are both retried once
        after every waiting drone has been re-routed.

        Args:
            turn: One-based number of the turn being run.

        Returns:
            The recorded state after the turn.

        Raises:
            RuntimeError: If no drone can move even after every
                waiting drone has been re-routed, or the capacity
                rules still cannot be satisfied, which freezes the
                world and can never complete the simulation.
        """
        failure: str | None = None
        try:
            step = self._attempt_turn(turn)
        except RuntimeError as exc:
            failure = str(exc)
            step = None
        if step is None:
            step = self._rerun_after_reroute(turn, failure)
        return step

    def _rerun_after_reroute(
        self, turn: int, failure: str | None
    ) -> SimulationStep:
        """Retry a turn once every waiting drone has a fresh route.

        Args:
            turn: One-based number of the turn being run.
            failure: Message of the first attempt's capacity error,
                or ``None`` when the first attempt found no move.

        Returns:
            The recorded state after the retried turn.

        Raises:
            RuntimeError: If the retried turn is still frozen or
                still fails a capacity rule, which freezes the world
                and can never complete the simulation.
        """
        self._reroute_all()
        try:
            step = self._attempt_turn(turn)
        except RuntimeError as exc:
            raise RuntimeError(
                f"Simulation stuck on turn {turn}: {exc}"
            ) from exc
        if step is None:
            if failure is not None:
                raise RuntimeError(
                    f"Simulation stuck on turn {turn}: {failure}"
                )
            raise RuntimeError(
                f"Simulation deadlocked on turn {turn}: "
                "no drone can move"
            )
        return step

    def run(self) -> list[SimulationStep]:
        """Run the simulation until every drone is delivered.

        Returns:
            One recorded step per turn, in order.
        """
        steps: list[SimulationStep] = []
        turn = 0
        while len(self.delivered) < self.nb_drones:
            turn += 1
            steps.append(self._run_turn(turn))
        return steps
