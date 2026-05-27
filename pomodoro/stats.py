"""统计数据管理模块"""
import json
import os
from datetime import datetime, date
from dataclasses import dataclass, asdict, field
from typing import Dict, List


@dataclass
class DailyStats:
    date: str
    pomodoros_completed: int = 0
    total_work_seconds: int = 0

    @property
    def total_work_minutes(self) -> int:
        return self.total_work_seconds // 60


class Stats:
    DEFAULT_FILENAME = "stats.json"

    def __init__(self, data_dir: str):
        self.data_dir = data_dir
        self.daily_stats: Dict[str, DailyStats] = {}
        self._ensure_data_dir()
        self.load()

    def _ensure_data_dir(self):
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)

    def _get_filepath(self) -> str:
        return os.path.join(self.data_dir, self.DEFAULT_FILENAME)

    def load(self):
        filepath = self._get_filepath()
        if os.path.exists(filepath):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.daily_stats = {
                        k: DailyStats(**v) for k, v in data.get('daily', {}).items()
                    }
            except (json.JSONDecodeError, TypeError):
                self.daily_stats = {}

    def save(self):
        filepath = self._get_filepath()
        data = {
            'daily': {k: asdict(v) for k, v in self.daily_stats.items()}
        }
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def _get_today_key(self) -> str:
        return date.today().isoformat()

    def _get_or_create_today(self) -> DailyStats:
        today_key = self._get_today_key()
        if today_key not in self.daily_stats:
            self.daily_stats[today_key] = DailyStats(date=today_key)
        return self.daily_stats[today_key]

    def record_pomodoro(self, work_seconds: int):
        today = self._get_or_create_today()
        today.pomodoros_completed += 1
        today.total_work_seconds += work_seconds
        self.save()

    def get_today_stats(self) -> DailyStats:
        return self._get_or_create_today()

    def get_total_pomodoros(self, days: int = 30) -> int:
        """获取最近N天的总番茄数"""
        total = 0
        cutoff = date.today()
        for key, stats in self.daily_stats.items():
            stats_date = date.fromisoformat(stats.date)
            delta = (cutoff - stats_date).days
            if 0 <= delta < days:
                total += stats.pomodoros_completed
        return total

    def get_total_work_minutes(self, days: int = 30) -> int:
        """获取最近N天的总工作分钟数"""
        total = 0
        cutoff = date.today()
        for key, stats in self.daily_stats.items():
            stats_date = date.fromisoformat(stats.date)
            delta = (cutoff - stats_date).days
            if 0 <= delta < days:
                total += stats.total_work_minutes
        return total
