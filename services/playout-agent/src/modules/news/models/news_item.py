from typing import Optional, TypedDict


class NewsItem(TypedDict):
    id: str
    title: str
    subtitle: str
    description: str
    summary: str
    source: str
    url: str
    image_url: str
    published: str
    category: str
    region: str
    relevance_score: int
    is_breaking: bool
    audio_url: Optional[str]
    read_count: int
    last_read: Optional[str]
