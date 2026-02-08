import requests
from typing import Dict, Any, Optional, List
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

GAMMA_API_URL = "https://gamma-api.polymarket.com"


def _session() -> requests.Session:
    session = requests.Session()
    retries = Retry(total=5, backoff_factor=1, status_forcelist=[502, 503, 504])
    session.mount('https://', HTTPAdapter(max_retries=retries))
    return session


def fetch_event_by_slug(slug: str) -> Optional[Dict[str, Any]]:
    """Fetches event details by slug from Gamma API."""
    url = f"{GAMMA_API_URL}/events"
    params = {"slug": slug}
    try:
        response = _session().get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
        if isinstance(data, list) and len(data) > 0:
            return data[0]
        return None
    except Exception as e:
        print(f"Error fetching event by slug {slug}: {e}")
        return None


def fetch_markets_for_event(event_slug: str) -> List[Dict[str, Any]]:
    """
    Fetches all markets under an event.
    First gets the event, then extracts markets from it.
    """
    event_data = fetch_event_by_slug(event_slug)
    if not event_data:
        return []

    # Gamma API event response includes a 'markets' array
    markets = event_data.get('markets', [])
    if markets:
        return markets

    # Fallback: try fetching market directly by slug
    market = fetch_market_by_slug(event_slug)
    if market:
        return [market]
    return []


def fetch_market_by_slug(slug: str) -> Optional[Dict[str, Any]]:
    """Fetches market details by slug from Gamma API."""
    url = f"{GAMMA_API_URL}/markets"
    params = {"slug": slug}
    try:
        response = _session().get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
        if isinstance(data, list) and len(data) > 0:
            return data[0]
        elif isinstance(data, dict):
            return data
        return None
    except Exception as e:
        print(f"Error fetching market by slug {slug}: {e}")
        return None
