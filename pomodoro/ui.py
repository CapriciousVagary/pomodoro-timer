"""GUI界面模块"""
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Callable, Optional
from .timer import TimerState, PhaseType, PomodoroTimer, TimerConfig
from .settings import Settings, AppSettings
from .stats import Stats


class PomodoroUI:
    def __init__(self, settings: Settings, stats: Stats):
        self.settings = settings
        self.stats = stats

        self.timer: Optional[PomodoroTimer] = None
        self._on_minimize_to_tray: Optional[Callable] = None
        self._on_close: Optional[Callable] = None

        self._setup_window()
        self._create_widgets()
        self._setup_timer()

    def _setup_window(self):
        self.root = tk.Tk()
        self.root.title("番茄钟")
        self.root.geometry("320x400")
        self.root.resizable(False, False)

        self.root.protocol("WM_DELETE_WINDOW", self._on_window_close)
        self.root.bind("<Escape>", lambda e: self.root.iconify())

    def _create_widgets(self):
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 计时显示区域
        self._create_timer_display(main_frame)

        # 控制按钮区域
        self._create_control_buttons(main_frame)

        # 统计显示区域
        self._create_stats_display(main_frame)

        # 设置按钮
        settings_btn = ttk.Button(main_frame, text="⚙ 设置", command=self._show_settings)
        settings_btn.pack(side=tk.LEFT, padx=5)

        stats_btn = ttk.Button(main_frame, text="📊 统计", command=self._show_stats_window)
        stats_btn.pack(side=tk.LEFT, padx=5)

    def _create_timer_display(self, parent):
        frame = ttk.Frame(parent)
        frame.pack(fill=tk.X, pady=20)

        # 阶段标签
        self.phase_label = ttk.Label(frame, text="工作中", font=("Arial", 14))
        self.phase_label.pack()

        # 时间显示
        self.time_label = ttk.Label(frame, text="25:00", font=("Arial", 48, "bold"))
        self.time_label.pack()

        # 番茄计数
        self.pomodoro_count_label = ttk.Label(frame, text="已完成: 0 个番茄", font=("Arial", 10))
        self.pomodoro_count_label.pack()

    def _create_control_buttons(self, parent):
        frame = ttk.Frame(parent)
        frame.pack(fill=tk.X, pady=10)

        self.start_btn = ttk.Button(frame, text="▶ 开始", width=10, command=self._toggle_timer)
        self.start_btn.pack(side=tk.LEFT, padx=5)

        self.reset_btn = ttk.Button(frame, text="↺ 重置", width=10, command=self._reset_timer)
        self.reset_btn.pack(side=tk.LEFT, padx=5)

        self.skip_btn = ttk.Button(frame, text="⏭ 跳过", width=10, command=self._skip_phase)
        self.skip_btn.pack(side=tk.LEFT, padx=5)

    def _create_stats_display(self, parent):
        frame = ttk.LabelFrame(parent, text="今日统计", padding="5")
        frame.pack(fill=tk.X, pady=10)

        self.today_pomodoros_label = ttk.Label(frame, text="番茄: 0")
        self.today_pomodoros_label.pack(anchor=tk.W)

        self.today_time_label = ttk.Label(frame, text="专注: 0 分钟")
        self.today_time_label.pack(anchor=tk.W)

    def _setup_timer(self):
        config = self._get_timer_config()
        self.timer = PomodoroTimer(config)
        self.timer.set_callbacks(
            on_tick=self._on_timer_tick,
            on_phase_complete=self._on_phase_complete,
            on_state_change=self._on_timer_state_change
        )
        self._update_display()

    def _get_timer_config(self) -> TimerConfig:
        s = self.settings.settings
        return TimerConfig(
            work_duration=s.work_duration * 60,
            short_break=s.short_break * 60,
            long_break=s.long_break * 60,
            pomodoros_until_long_break=s.pomodoros_until_long_break
        )

    def _toggle_timer(self):
        if self.timer:
            self.timer.toggle()

    def _reset_timer(self):
        if self.timer:
            self.timer.reset()
            self._update_display()

    def _skip_phase(self):
        if self.timer:
            self.timer.skip()
            self._update_display()

    def _on_timer_tick(self, remaining: int):
        self._update_display()

    def _on_phase_complete(self, phase: PhaseType):
        if phase == PhaseType.WORK:
            s = self.settings.settings
            self.stats.record_pomodoro(s.work_duration * 60)
            self._update_stats_display()

            if s.notification_enabled:
                self._show_notification("番茄完成!", f"休息一下吧 ({self._get_break_time_str()})")

            if s.sound_enabled:
                self._play_sound()

    def _get_break_time_str(self) -> str:
        if self.timer:
            if self.timer.phase == PhaseType.LONG_BREAK:
                return f"{self.settings.settings.long_break}分钟长休息"
            else:
                return f"{self.settings.settings.short_break}分钟短休息"
        return ""

    def _on_timer_state_change(self, state: TimerState):
        if state == TimerState.RUNNING:
            self.start_btn.config(text="⏸ 暂停")
        else:
            self.start_btn.config(text="▶ 开始")

    def _update_display(self):
        if self.timer:
            self.time_label.config(text=self.timer.get_remaining_time_str())
            self.phase_label.config(text=self.timer.get_phase_name())
            self.pomodoro_count_label.config(
                text=f"已完成: {self.timer.total_pomodoros} 个番茄"
            )

    def _update_stats_display(self):
        today = self.stats.get_today_stats()
        self.today_pomodoros_label.config(text=f"番茄: {today.pomodoros_completed}")
        self.today_time_label.config(text=f"专注: {today.total_work_minutes} 分钟")

    def _show_notification(self, title: str, message: str):
        try:
            from win10toast import ToastNotifier
            toaster = ToastNotifier()
            toaster.show_toast(title, message, duration=5, threaded=True)
        except Exception:
            pass

    def _play_sound(self):
        try:
            import winsound
            winsound.Beep(1000, 500)
        except Exception:
            pass

    def _show_settings(self):
        SettingsDialog(self.root, self.settings, self._on_settings_changed)

    def _on_settings_changed(self):
        if self.timer:
            self.timer.update_config(self._get_timer_config())
            if self.timer.state == TimerState.IDLE:
                self.timer.reset()
            self._update_display()

    def _show_stats_window(self):
        StatsWindow(self.root, self.stats)

    def _on_window_close(self):
        if self._on_close:
            self._on_close()
        else:
            self.root.destroy()

    def set_callbacks(self, on_minimize_to_tray=None, on_close=None):
        self._on_minimize_to_tray = on_minimize_to_tray
        self._on_close = on_close

    def update_timer(self):
        if self.timer:
            self.timer.update()

    def get_timer_state(self) -> TimerState:
        if self.timer:
            return self.timer.state
        return TimerState.IDLE

    def get_phase(self) -> PhaseType:
        if self.timer:
            return self.timer.phase
        return PhaseType.WORK

    def get_time_str(self) -> str:
        if self.timer:
            return self.timer.get_remaining_time_str()
        return "00:00"

    def run(self):
        self._update_stats_display()
        self.root.mainloop()


class SettingsDialog:
    def __init__(self, parent, settings: Settings, on_save: Callable):
        self.settings = settings
        self.on_save = on_save

        self.dialog = tk.Toplevel(parent)
        self.dialog.title("设置")
        self.dialog.geometry("300x350")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()

        self._create_widgets()

    def _create_widgets(self):
        frame = ttk.Frame(self.dialog, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)

        s = self.settings.settings

        # 工作时长
        ttk.Label(frame, text="工作时长 (分钟):").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.work_var = tk.IntVar(value=s.work_duration)
        ttk.Spinbox(frame, from_=1, to=60, textvariable=self.work_var, width=10).grid(row=0, column=1, pady=5)

        # 短休息时长
        ttk.Label(frame, text="短休息 (分钟):").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.short_break_var = tk.IntVar(value=s.short_break)
        ttk.Spinbox(frame, from_=1, to=30, textvariable=self.short_break_var, width=10).grid(row=1, column=1, pady=5)

        # 长休息时长
        ttk.Label(frame, text="长休息 (分钟):").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.long_break_var = tk.IntVar(value=s.long_break)
        ttk.Spinbox(frame, from_=1, to=60, textvariable=self.long_break_var, width=10).grid(row=2, column=1, pady=5)

        # 长休息间隔
        ttk.Label(frame, text="长休息间隔 (番茄数):").grid(row=3, column=0, sticky=tk.W, pady=5)
        self.long_break_interval_var = tk.IntVar(value=s.pomodoros_until_long_break)
        ttk.Spinbox(frame, from_=2, to=10, textvariable=self.long_break_interval_var, width=10).grid(row=3, column=1, pady=5)

        # 通知开关
        self.notification_var = tk.BooleanVar(value=s.notification_enabled)
        ttk.Checkbutton(frame, text="启用通知提醒", variable=self.notification_var).grid(row=4, column=0, columnspan=2, sticky=tk.W, pady=5)

        # 声音开关
        self.sound_var = tk.BooleanVar(value=s.sound_enabled)
        ttk.Checkbutton(frame, text="启用声音提醒", variable=self.sound_var).grid(row=5, column=0, columnspan=2, sticky=tk.W, pady=5)

        # 自动开始休息
        self.auto_break_var = tk.BooleanVar(value=s.auto_start_break)
        ttk.Checkbutton(frame, text="自动开始休息", variable=self.auto_break_var).grid(row=6, column=0, columnspan=2, sticky=tk.W, pady=5)

        # 按钮
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=7, column=0, columnspan=2, pady=20)

        ttk.Button(btn_frame, text="保存", command=self._save).pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text="取消", command=self.dialog.destroy).pack(side=tk.LEFT, padx=10)

    def _save(self):
        self.settings.update(
            work_duration=self.work_var.get(),
            short_break=self.short_break_var.get(),
            long_break=self.long_break_var.get(),
            pomodoros_until_long_break=self.long_break_interval_var.get(),
            notification_enabled=self.notification_var.get(),
            sound_enabled=self.sound_var.get(),
            auto_start_break=self.auto_break_var.get()
        )
        self.on_save()
        self.dialog.destroy()


class StatsWindow:
    def __init__(self, parent, stats: Stats):
        self.stats = stats

        self.window = tk.Toplevel(parent)
        self.window.title("统计数据")
        self.window.geometry("300x250")
        self.window.resizable(False, False)
        self.window.transient(parent)

        self._create_widgets()

    def _create_widgets(self):
        frame = ttk.Frame(self.window, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)

        # 今日统计
        today = self.stats.get_today_stats()
        ttk.Label(frame, text="今日", font=("Arial", 12, "bold")).pack(anchor=tk.W)
        ttk.Label(frame, text=f"  番茄: {today.pomodoros_completed} 个").pack(anchor=tk.W)
        ttk.Label(frame, text=f"  专注: {today.total_work_minutes} 分钟").pack(anchor=tk.W)

        ttk.Separator(frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)

        # 最近30天统计
        total_pomodoros = self.stats.get_total_pomodoros(30)
        total_minutes = self.stats.get_total_work_minutes(30)

        ttk.Label(frame, text="最近30天", font=("Arial", 12, "bold")).pack(anchor=tk.W)
        ttk.Label(frame, text=f"  番茄: {total_pomodoros} 个").pack(anchor=tk.W)
        ttk.Label(frame, text=f"  专注: {total_minutes} 分钟").pack(anchor=tk.W)
        ttk.Label(frame, text=f"  日均: {total_pomodoros // 30 if total_pomodoros else 0} 个").pack(anchor=tk.W)

        ttk.Button(frame, text="关闭", command=self.window.destroy).pack(pady=15)
