from datetime import datetime, timezone
from threading import Lock
from typing import Dict, Optional


class URLEntry:
    """Represents a URL entry with metadata."""
    
    def __init__(self, original_url: str, short_code: str):
        self.original_url = original_url
        self.short_code = short_code
        self.clicks = 0
        self.created_at = datetime.now(timezone.utc)
    
    def increment_clicks(self):
        """Thread-safe increment of click count."""
        self.clicks += 1
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization."""
        return {
            'url': self.original_url,
            'short_code': self.short_code,
            'clicks': self.clicks,
            'created_at': self.created_at.isoformat()
        }


class URLStorage:
    """Thread-safe in-memory storage for URL mappings."""
    
    def __init__(self):
        self._url_map: Dict[str, URLEntry] = {}
        self._lock = Lock()
    
    def store_url(self, original_url: str, short_code: str) -> URLEntry:
        """Store a new URL mapping."""
        with self._lock:
            if short_code in self._url_map:
                raise ValueError(f"Short code '{short_code}' already exists")
            
            entry = URLEntry(original_url, short_code)
            self._url_map[short_code] = entry
            return entry
    
    def get_url_entry(self, short_code: str) -> Optional[URLEntry]:
        """Retrieve URL entry by short code."""
        with self._lock:
            return self._url_map.get(short_code)
    
    def increment_clicks(self, short_code: str) -> bool:
        """Increment click count for a short code."""
        with self._lock:
            entry = self._url_map.get(short_code)
            if entry:
                entry.increment_clicks()
                return True
            return False
    
    def get_all_entries(self) -> Dict[str, URLEntry]:
        """Get all URL entries (for testing purposes)."""
        with self._lock:
            return self._url_map.copy()


# Global storage instance
url_storage = URLStorage()