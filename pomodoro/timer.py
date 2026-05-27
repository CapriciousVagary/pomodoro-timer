"""计时器核心逻辑"""
import time
from enum import Enum
from typing import Callable, Optional
from dataclasses import dataclass


class TimerState(Enum):
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"


class PhaseType(Enum):
    WORK = "work"
    SHORT_BREAK = "short_break"
    LONG_BREAK = "long_break"


@dataclass
class TimerConfig:
    work_duration: int  # 秒
    short_break: int
    long_break: int
    pomodoros_until_long_break: int


class PomodoroTimer:
    def __init__(self, config: TimerConfig):
        self.config = config
        self.state = TimerState.IDLE
        self.phase = PhaseType.WORK
        self.remaining_seconds = config.work_duration
        self.completed_pomodoros = 0
        self.total_pomodoros = 0

        self._on_tick: Optional[Callable[[int], None]] = None
        self._on_phase_complete: Optional[Callable[[PhaseType], None]] = None
        self._on_state_change: Optional[Callable[[TimerState], None]] = None

        self._last_tick_time = 0

    def set_callbacks(self, on_tick=None, on_phase_complete=None, on_state_change=None):
        self._on_tick = on_tick
        self._on_phase_complete = on_phase_complete
        self._on_state_change = on_state_change

    def _notify_tick(self):
        if self._on_tick:
            self._on_tick(self.remaining_seconds)

    def _notify_phase_complete(self):
        if self._on_phase_complete:
            self._on_phase_complete(self.phase)

    def _notify_state_change(self):
        if self._on_state_change:
            self._on_state_change(self.state)

    def start(self):
        if self.state == TimerState.IDLE or self.state == TimerState.PAUSED:
            self.state = TimerState.RUNNING
            self._last_tick_time = time.time()
            self._notify_state_change()

    def pause(self):
        if self.state == TimerState.RUNNING:
            self.state = TimerState.PAUSED
            self._notify_state_change()

    def toggle(self):
        if self.state == TimerState.RUNNING:
            self.pause()
        else:
            self.start()

    def reset(self):
        self.state = TimerState.IDLE
        self._set_phase_duration()
        self._notify_tick()
        self._notify_state_change()

    def skip(self):
        self._advance_phase()

    def _set_phase_duration(self):
        if self.phase == PhaseType.WORK:
            self.remaining_seconds = self.config.work_duration
        elif self.phase == PhaseType.SHORT_BREAK:
            self.remaining_seconds = self.config.short_break
        else:
            self.remaining_seconds = self.config.long_break

    def _advance_phase(self):
        if self.phase == PhaseType.WORK:
            self.completed_pomodoros += 1
            self.total_pomodoros += 1
            if self.completed_pomodoros >= self.config.pomodoros_until_long_break:
                self.phase = PhaseType.LONG_BREAK
                self.completed_pomodoros = 0
            else:
                self.phase = PhaseType.SHORT_BREAK
        else:
            self.phase = PhaseType.WORK

        self._set_phase_duration()
        self.state = TimerState.IDLE

    def update(self) -> bool:
        """更新计时器，返回True表示需要继续更新"""
        if self.state != TimerState.RUNNING:
            return False

        current_time = time.time()
        elapsed = current_time - self._last_tick_time

        if elapsed >= 1.0:
            self._last_tick_time = current_time
            self.remaining_seconds -= 1

            if self.remaining_seconds <= 0:
                self._notify_tick()
                self._notify_phase_complete()
                self._advance_phase()
            else:
                self._notify_tick()

        return True

    def get_phase_name(self) -> str:
        names = {
            PhaseType.WORK: "工作中",
            PhaseType.SHORT_BREAK: "短休息",
            PhaseType.LONG_BREAK: "长休息"
        }
        return names[self.phase]

    def get_remaining_time_str(self) -> str:
        minutes = self.remaining_seconds // 60
        seconds = self.remaining_seconds % 60
        return f"{minutes:02d}:{seconds:02d}"

    def update_config(self, config: TimerConfig):
        self.config = config
        if self.state == TimerState.IDLE:
            self._set_phase_duration()
            self._notify_tick()  # 通知显示更新
