"""设置管理模块"""
import json
import os
from dataclasses import dataclass, asdict
from typing import Optional


@dataclass
class AppSettings:
    work_duration: int = 25  # 分钟
    short_break: int = 5
    long_break: int = 15
    pomodoros_until_long_break: int = 4
    notification_enabled: bool = True
    sound_enabled: bool = True
    auto_start_break: bool = True
    auto_start_pomodoro: bool = False


class Settings:
    DEFAULT_FILENAME = "settings.json"

    def __init__(self, data_dir: str):
        self.data_dir = data_dir
        self.settings = AppSettings()
        self._ensure_data_dir()
        self.load()

    def _ensure_data_dir(self):
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)

    def _get_filepath(self) -> str:
        return os.path.join(self.data_dir, self.DEFAULT_FILENAME)

    def load(self) -> AppSettings:
        filepath = self._get_filepath()
        if os.path.exists(filepath):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.settings = AppSettings(**data)
            except (json.JSONDecodeError, TypeError):
                self.settings = AppSettings()
        return self.settings

    def save(self):
        filepath = self._get_filepath()
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(asdict(self.settings), f, indent=2, ensure_ascii=False)

    def update(self, **kwargs):
        for key, value in kwargs.items():
            if hasattr(self.settings, key):
                setattr(self.settings, key, value)
        self.save()

    def get(self, key: str, default=None):
        return getattr(self.settings, key, default)
