"""Faults collected between instrument ticks in a single physical world."""


class FaultMonitor:
    def __init__(self):
        self.failure = None
        self.pending_faults = {}
        self._permanent = {}
        self._below_bench = set()

    def fault(self, code, recoverable=False):
        if code in self._permanent:
            return
        if not recoverable:
            self._permanent[code] = True
        self.pending_faults[code] = recoverable
        self.failure = code if recoverable else self.failure or code

    def check_drop(self, code, height, cutoff, bench):
        """Re-arm at worktop height so a bounce about the cutoff counts once."""
        if height >= bench:
            self._below_bench.discard(code)
        elif height < cutoff and code not in self._below_bench:
            self._below_bench.add(code)
            self.fault(code, recoverable=True)

    def acknowledge(self):
        """Clear reported events, keeping irreversible process failures latched."""
        self.pending_faults.clear()
        self.failure = next(iter(self._permanent), None)
