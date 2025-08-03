import random
import string
import re
from urllib.parse import urlparse
from typing import Set


def generate_short_code(length: int = 6, used_codes: Set[str] = None) -> str:
    """
    Generate a random alphanumeric short code.
    
    Args:
        length: Length of the code (default 6)
        used_codes: Set of already used codes to avoid duplicates
    
    Returns:
        A unique short code
    """
    if used_codes is None:
        used_codes = set()
    
    characters = string.ascii_letters + string.digits
    max_attempts = 1000  # Prevent infinite loop
    
    for _ in range(max_attempts):
        code = ''.join(random.choice(characters) for _ in range(length))
        if code not in used_codes:
            return code
    
    raise RuntimeError("Unable to generate unique short code after maximum attempts")


def validate_url(url: str) -> bool:
    """
    Validate if a URL is properly formatted.
    
    Args:
        url: URL string to validate
    
    Returns:
        True if URL is valid, False otherwise
    """
    if not url or not isinstance(url, str):
        return False
    
    # Basic URL format validation
    url_pattern = re.compile(
        r'^https?://'  # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain...
        r'localhost|'  # localhost...
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
        r'(?::\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    
    if not url_pattern.match(url):
        return False
    
    try:
        parsed = urlparse(url)
        return all([
            parsed.scheme in ['http', 'https'],
            parsed.netloc,
            len(url) <= 2048  # Reasonable URL length limit
        ])
    except Exception:
        return False


def normalize_url(url: str) -> str:
    """
    Normalize URL by ensuring it has a scheme.
    
    Args:
        url: URL to normalize
    
    Returns:
        Normalized URL
    """
    if not url.startswith(('http://', 'https://')):
        return f'https://{url}'
    return url


def is_safe_url(url: str) -> bool:
    """
    Check if URL is safe (basic security check).
    
    Args:
        url: URL to check
    
    Returns:
        True if URL appears safe, False otherwise
    """
    # Block localhost and private IPs for security
    parsed = urlparse(url)
    hostname = parsed.hostname
    
    if not hostname:
        return False
    
    # Block common unsafe patterns
    unsafe_patterns = [
        'localhost',
        '127.0.0.1',
        '0.0.0.0',
        '::1'
    ]
    
    for pattern in unsafe_patterns:
        if pattern in hostname.lower():
            return False
    
    return True