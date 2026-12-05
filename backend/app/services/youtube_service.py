import hashlib
import time
from typing import Any, Dict, List, Optional
from urllib.parse import quote_plus

import requests

from app.core.config import settings

_CACHE: Dict[str, tuple] = {}
_TTL_SECONDS = 60 * 60 * 6

LEARNING_TOPICS = [
    {"skill": "Java", "query": "Java programming tutorial for beginners", "level": "Beginner"},
    {"skill": "Python", "query": "Python programming tutorial for beginners", "level": "Beginner"},
    {"skill": "DSA", "query": "data structures and algorithms tutorial", "level": "Intermediate"},
    {"skill": "SQL", "query": "SQL and DBMS tutorial for beginners", "level": "Beginner"},
    {"skill": "Data Science", "query": "data science and machine learning course", "level": "Intermediate"},
    {"skill": "Artificial Intelligence", "query": "artificial intelligence explained for beginners", "level": "Beginner"},
    {"skill": "Web Development", "query": "web development HTML CSS JavaScript tutorial", "level": "Beginner"},
    {"skill": "Git", "query": "Git and GitHub tutorial for beginners", "level": "Beginner"},
    {"skill": "Cloud Computing", "query": "cloud computing AWS Azure basics tutorial", "level": "Intermediate"},
    {"skill": "Interview preparation", "query": "software engineering interview preparation", "level": "Intermediate"},
]


def _cache_get(key: str):
    item = _CACHE.get(key)
    if not item:
        return None
    expires, value = item
    if expires < time.time():
        _CACHE.pop(key, None)
        return None
    return value


def _cache_set(key: str, value):
    _CACHE[key] = (time.time() + _TTL_SECONDS, value)


def youtube_search_url(query: str) -> str:
    return f"https://www.youtube.com/results?search_query={quote_plus(query)}"


def fallback_resources(skill: str, level: str = "Beginner") -> Dict[str, Any]:
    query = f"{skill} {level} tutorial"
    return {
        "provider": "youtube_search",
        "api_configured": False,
        "disclaimer": (
            "YouTube Data API is not configured. These are official YouTube search links for the requested skill, "
            "not specific video metadata. Set YOUTUBE_API_KEY to load titles, thumbnails, channels, and durations."
        ),
        "items": [
            {
                "resource_key": hashlib.sha256(query.encode()).hexdigest()[:24],
                "title": f"Search YouTube for: {query}",
                "url": youtube_search_url(query),
                "thumbnail": None,
                "channel": None,
                "duration": None,
                "skill": skill,
                "level": level,
                "estimated_learning_time": None,
                "is_search_fallback": True,
            }
        ],
    }


def search_skill_videos(skill: str, level: str = "Beginner", max_results: int = 6) -> Dict[str, Any]:
    skill = (skill or "programming").strip()
    cache_key = f"{skill}|{level}|{max_results}"
    cached = _cache_get(cache_key)
    if cached:
        return cached

    if not settings.YOUTUBE_API_KEY:
        result = fallback_resources(skill, level)
        _cache_set(cache_key, result)
        return result

    params = {
        "part": "snippet",
        "q": f"{skill} {level} tutorial educational",
        "type": "video",
        "maxResults": max(1, min(max_results, 10)),
        "safeSearch": "strict",
        "videoEmbeddable": "true",
        "relevanceLanguage": "en",
        "key": settings.YOUTUBE_API_KEY,
    }
    try:
        resp = requests.get(
            "https://www.googleapis.com/youtube/v3/search",
            params=params,
            timeout=12,
        )
        if resp.status_code != 200:
            result = fallback_resources(skill, level)
            result["disclaimer"] = (
                f"YouTube Data API returned HTTP {resp.status_code}. Showing official search links instead of invented videos."
            )
            return result
        payload = resp.json()
        video_ids = [item["id"]["videoId"] for item in payload.get("items", []) if item.get("id", {}).get("videoId")]
        details = {}
        if video_ids:
            det = requests.get(
                "https://www.googleapis.com/youtube/v3/videos",
                params={
                    "part": "contentDetails,snippet",
                    "id": ",".join(video_ids),
                    "key": settings.YOUTUBE_API_KEY,
                },
                timeout=12,
            )
            if det.status_code == 200:
                for v in det.json().get("items", []):
                    details[v["id"]] = v

        items = []
        for vid in video_ids:
            meta = details.get(vid, {})
            snippet = meta.get("snippet") or next(
                (i["snippet"] for i in payload.get("items", []) if i.get("id", {}).get("videoId") == vid),
                {},
            )
            duration = (meta.get("contentDetails") or {}).get("duration")
            items.append(
                {
                    "resource_key": vid,
                    "title": snippet.get("title"),
                    "url": f"https://www.youtube.com/watch?v={vid}",
                    "thumbnail": ((snippet.get("thumbnails") or {}).get("medium") or {}).get("url"),
                    "channel": snippet.get("channelTitle"),
                    "duration": duration,
                    "skill": skill,
                    "level": level,
                    "estimated_learning_time": duration,
                    "is_search_fallback": False,
                }
            )
        result = {
            "provider": "youtube_data_api",
            "api_configured": True,
            "disclaimer": "Video metadata comes from the YouTube Data API for the requested skill query.",
            "items": items,
        }
        _cache_set(cache_key, result)
        return result
    except requests.RequestException:
        result = fallback_resources(skill, level)
        result["disclaimer"] = "YouTube Data API is unreachable. Showing official search links instead."
        return result


def catalog_for_user(skills: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    wanted = [s.lower() for s in (skills or [])]
    topics = LEARNING_TOPICS
    if wanted:
        matched = [t for t in LEARNING_TOPICS if any(w in t["skill"].lower() or t["skill"].lower() in w for w in wanted)]
        topics = matched or LEARNING_TOPICS
    out = []
    for topic in topics:
        payload = search_skill_videos(topic["skill"], topic["level"])
        out.append({**topic, **payload})
    return out
