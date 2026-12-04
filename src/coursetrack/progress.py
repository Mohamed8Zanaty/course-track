import re
from dataclasses import dataclass

_ISO8601_RE = re.compile(
    r"^PT(?:(?P<hours>\d+)H)?(?:(?P<minutes>\d+)M)?(?:(?P<seconds>\d+)S)?$"
)

def parse_iso8601_duration(value: str) -> int:
    if not value: 
        return 0
    match = _ISO8601_RE.match(value.strip())
    if not match:
        return 0
    parts = match.groupdict()
    hours = int(parts["hours"] or 0)
    minutes = int(parts["minutes"] or 0)
    seconds = int(parts["seconds"] or 0)
    return hours * 3600 + minutes * 60 + seconds

def format_duration(total_seconds: int) -> str:
    total_seconds = max(0, int(total_seconds))
    hours, rem = divmod(total_seconds, 3600)
    minutes, seconds = divmod(rem, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return f"{minutes}:{seconds:02d}"

@dataclass
class Progress:
    watched_count: int
    total_count: int
    watched_seconds: int
    total_seconds: int

    @property
    def count_percent(self) -> float:
        if self.total_count == 0:
            return 0.0
        return self.watched_count / self.total_count * 100

    @property
    def time_percent(self) -> float:
        if self.total_seconds == 0:
            return 0.0
        return self.watched_seconds / self.total_seconds * 100
    
    @property
    def remaining_seconds(self) -> int:
        return max(0, self.total_seconds - self.watched_seconds)

def summarize(videos) -> Progress:
    watched = [v for v in videos if v.is_watched]
    return Progress(
        watched_count=len(watched),
        total_count=len(videos),
        watched_seconds=sum(v.duration_seconds for v in watched),
        total_seconds=sum(v.duration_seconds for v in videos)
    )