import requests
from typing import Dict, Any, Optional

GAMMA_API_URL = "https://gamma-api.polymarket.com"

def fetch_market_by_slug(slug: str) -> Optional[Dict[str, Any]]:
    """
    Fetches market details by slug from Gamma API.
    """
    url = f"{GAMMA_API_URL}/markets"
    params = {"slug": slug}
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        # API usually returns a list
        if isinstance(data, list) and len(data) > 0:
            return data[0]
        elif isinstance(data, dict):
             # Some endpoints might return dict directly, though Gamma usually returns list for search
             return data
        return None
    except Exception as e:
        print(f"Error fetching market by slug {slug}: {e}")
        return None

def fetch_event_by_slug(slug: str) -> Optional[Dict[str, Any]]:
    """
    Fetches event details by slug from Gamma API.
    """
    url = f"{GAMMA_API_URL}/events"
    params = {"slug": slug}
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        if isinstance(data, list) and len(data) > 0:
            return data[0]
        return None
    except Exception as e:
        print(f"Error fetching event by slug {slug}: {e}")
        return None
