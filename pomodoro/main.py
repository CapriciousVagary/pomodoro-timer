"""番茄钟主程序"""
import os
import sys
import threading
from pathlib import Path

# 添加父目录到路径以支持模块导入
sys.path.insert(0, str(Path(__file__).parent.parent))

from pomodoro.settings import Settings
from pomodoro.stats import Stats
from pomodoro.ui import PomodoroUI
from pomodoro.tray import SystemTray
from pomodoro.timer import TimerState


def get_data_dir() -> str:
    """获取数据存储目录"""
    if sys.platform == 'win32':
        app_data = os.environ.get('APPDATA', os.path.expanduser('~'))
        return os.path.join(app_data, 'PomodoroTimer')
    else:
        return os.path.join(os.path.expanduser('~'), '.pomodoro_timer')


class PomodoroApp:
    def __init__(self):
        self.data_dir = get_data_dir()
        self.settings = Settings(self.data_dir)
        self.stats = Stats(self.data_dir)
        self.tray = SystemTray()
        self.ui = None
        self.running = True

    def run(self):
        # 创建UI
        self.ui = PomodoroUI(self.settings, self.stats)
        self.ui.set_callbacks(
            on_minimize_to_tray=self._on_minimize,
            on_close=self._on_close
        )

        # 设置托盘回调
        self.tray.set_callbacks(
            on_show_window=self._show_window,
            on_quit=self._quit_app,
            on_start=self._start_timer,
            on_pause=self._pause_timer,
            on_reset=self._reset_timer
        )

        # 在单独线程中启动托盘
        tray_thread = threading.Thread(target=self.tray.run, daemon=True)
        tray_thread.start()

        # 启动定时器更新循环
        self._start_update_loop()

        # 运行主界面
        self.ui.run()

    def _start_update_loop(self):
        """启动UI更新循环"""
        def update():
            if self.running:
                self.ui.update_timer()
                self._update_tray()
                self.ui.root.after(200, update)

        self.ui.root.after(100, update)

    def _update_tray(self):
        """更新托盘状态"""
        state = self.ui.get_timer_state()
        phase = self.ui.get_phase()
        time_str = self.ui.get_time_str()
        self.tray.update_display(time_str, phase, state)

    def _on_minimize(self):
        """最小化到托盘"""
        self.ui.root.withdraw()

    def _on_close(self):
        """关闭窗口时最小化到托盘"""
        self.ui.root.withdraw()

    def _show_window(self):
        """显示主窗口"""
        self.ui.root.deiconify()
        self.ui.root.lift()

    def _start_timer(self):
        """开始计时"""
        if self.ui and self.ui.timer:
            self.ui.timer.start()

    def _pause_timer(self):
        """暂停计时"""
        if self.ui and self.ui.timer:
            self.ui.timer.pause()

    def _reset_timer(self):
        """重置计时"""
        if self.ui and self.ui.timer:
            self.ui.timer.reset()
            self.ui._update_display()

    def _quit_app(self):
        """退出应用"""
        self.running = False
        if self.tray:
            self.tray.stop()
        if self.ui:
            self.ui.root.quit()


def main():
    app = PomodoroApp()
    app.run()


if __name__ == "__main__":
    main()
