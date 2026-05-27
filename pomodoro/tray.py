"""系统托盘模块"""
import threading
from typing import Callable, Optional
from PIL import Image, ImageDraw
from .timer import TimerState, PhaseType


class SystemTray:
    def __init__(self):
        self._tray = None
        self._on_show_window: Optional[Callable] = None
        self._on_quit: Optional[Callable] = None
        self._on_start: Optional[Callable] = None
        self._on_pause: Optional[Callable] = None
        self._on_reset: Optional[Callable] = None

        self._timer_state = TimerState.IDLE
        self._time_str = "25:00"
        self._phase = PhaseType.WORK

    def set_callbacks(self, on_show_window=None, on_quit=None,
                      on_start=None, on_pause=None, on_reset=None):
        self._on_show_window = on_show_window
        self._on_quit = on_quit
        self._on_start = on_start
        self._on_pause = on_pause
        self._on_reset = on_reset

    def _create_icon_image(self, text: str = "") -> Image.Image:
        """创建托盘图标"""
        size = 64
        image = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)

        # 绘制圆形背景
        if self._phase == PhaseType.WORK:
            color = (220, 53, 69, 255)  # 红色 - 工作
        elif self._phase == PhaseType.SHORT_BREAK:
            color = (40, 167, 69, 255)  # 绿色 - 短休息
        else:
            color = (0, 123, 255, 255)  # 蓝色 - 长休息

        draw.ellipse([4, 4, size-4, size-4], fill=color)

        # 绘制时间文字
        if text:
            try:
                from PIL import ImageFont
                font = ImageFont.truetype("arial.ttf", 20)
            except:
                font = ImageFont.load_default()

            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            x = (size - text_width) // 2
            y = (size - text_height) // 2 - 4
            draw.text((x, y), text, fill=(255, 255, 255, 255), font=font)

        return image

    def _create_menu(self):
        import pystray
        from pystray import MenuItem

        def get_toggle_text(item):
            return "暂停" if self._timer_state == TimerState.RUNNING else "开始"

        def get_time_text(item):
            return f"🍅 {self._time_str}"

        def toggle_callback():
            if self._timer_state == TimerState.RUNNING:
                if self._on_pause:
                    self._on_pause()
            else:
                if self._on_start:
                    self._on_start()

        return pystray.Menu(
            MenuItem(get_time_text, lambda: None, enabled=False),
            pystray.Menu.SEPARATOR,
            MenuItem(get_toggle_text, toggle_callback, default=True),
            MenuItem("重置", lambda: self._on_reset() if self._on_reset else None),
            pystray.Menu.SEPARATOR,
            MenuItem("显示窗口", lambda: self._on_show_window() if self._on_show_window else None),
            MenuItem("退出", lambda: self._on_quit() if self._on_quit else None),
        )

    def update_display(self, time_str: str, phase: PhaseType, state: TimerState):
        """更新托盘显示"""
        self._time_str = time_str
        self._phase = phase
        self._timer_state = state

        if self._tray:
            self._tray.icon = self._create_icon_image(time_str)
            self._tray.menu = self._create_menu()
            self._tray.title = f"番茄钟 - {self._get_phase_name()}"

    def _get_phase_name(self) -> str:
        names = {
            PhaseType.WORK: "工作中",
            PhaseType.SHORT_BREAK: "短休息",
            PhaseType.LONG_BREAK: "长休息"
        }
        return names[self._phase]

    def run(self):
        """在单独线程中运行托盘"""
        import pystray

        self._tray = pystray.Icon(
            "pomodoro",
            self._create_icon_image(self._time_str),
            "番茄钟",
            self._create_menu()
        )
        self._tray.run()

    def stop(self):
        """停止托盘"""
        if self._tray:
            self._tray.stop()

    def show_notification(self, title: str, message: str):
        """显示通知"""
        if self._tray:
            self._tray.remove_notification()
            self._tray.notify(message, title)
