"""Atomic state file replacement on Windows. Never remove the live file first."""
import os
import time


def replace_state(temporary, target):
    # Readers (including file indexers) may briefly open without delete sharing.
    # Retry just the rename. Never repeat a registry edit, install or core switch.
    for delay in (0.02, 0.05, 0.1, 0.2, None):
        try:
            os.replace(temporary, target)
            return
        except PermissionError as exc:
            if delay is None or getattr(exc, 'winerror', None) not in (5, 32, 33):
                raise
            time.sleep(delay)
