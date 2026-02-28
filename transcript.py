import re
import time
import logging
from typing import Optional
from youtube_transcript_api import (
    YouTubeTranscriptApi,
    TranscriptsDisabled,
    NoTranscriptFound,
    VideoUnavailable,
)
from config import MAX_TRANSCRIPT_CHARS, CACHE_TTL_SECONDS

logger = logging.getLogger(__name__)

# ── In-memory transcript cache ─────────────────────────────────────────────
# { video_id: { "text": str, "expires_at": float } }
_cache: dict = {}


def _cache_get(video_id: str) -> Optional[str]:
    entry = _cache.get(video_id)
    if entry and time.time() < entry["expires_at"]:
        logger.info(f"[cache] HIT for {video_id}")
        return entry["text"]
    if entry:
        del _cache[video_id]
    return None


def _cache_set(video_id: str, text: str):
    _cache[video_id] = {
        "text": text,
        "expires_at": time.time() + CACHE_TTL_SECONDS,
    }
    logger.info(f"[cache] Stored {video_id} ({len(text)} chars)")


# ── Helpers ────────────────────────────────────────────────────────────────

def extract_video_id(url: str) -> Optional[str]:
    """Extract video ID from any YouTube URL format."""
    # Try 'v' parameter first (handles ?v= and &v=)
    v_match = re.search(r"[?&]v=([A-Za-z0-9_-]{11})", url)
    if v_match:
        return v_match.group(1)

    # youtu.be short links
    short_match = re.search(r"youtu\.be/([A-Za-z0-9_-]{11})", url)
    if short_match:
        return short_match.group(1)

    # embed and shorts
    other_match = re.search(r"(?:embed|shorts)/([A-Za-z0-9_-]{11})", url)
    if other_match:
        return other_match.group(1)

    return None


def is_youtube_url(url: str) -> bool:
    return bool(re.search(r"youtube\.com|youtu\.be", url, re.I))


def chunk_text(text: str, max_chars: int = MAX_TRANSCRIPT_CHARS) -> list:
    """Split long transcripts into chunks that fit the LLM context window."""
    if len(text) <= max_chars:
        return [text]
    chunks = []
    start = 0
    while start < len(text):
        end = start + max_chars
        if end < len(text):
            # Try to break at sentence boundary
            break_at = text.rfind(". ", start, end)
            if break_at > start + max_chars // 2:
                end = break_at + 1
        chunks.append(text[start:end].strip())
        start = end
    return chunks


def _segments_to_text(segments: list) -> str:
    """Convert transcript segments list to clean plain text."""
    parts = []
    for seg in segments:
        text = seg.get("text", "")
        if isinstance(text, str):
            text = text.replace("\n", " ").strip()
            if text and text not in ("[Music]", "♪", "[Applause]", "[Laughter]"):
                parts.append(text)
    return re.sub(r"\s+", " ", " ".join(parts)).strip()


# ── Main fetch function ────────────────────────────────────────────────────

def fetch_transcript(url: str) -> dict:
    """
    Fetch YouTube transcript. Returns {"text": str, "video_id": str}.
    Raises ValueError with error code on failure.
    """
    video_id = extract_video_id(url)
    if not video_id:
        raise ValueError("INVALID_URL")

    logger.info(f"[transcript] Fetching: {video_id}")

    # Return cached version if available
    cached = _cache_get(video_id)
    if cached:
        return {"text": cached, "video_id": video_id}

    try:
        # transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
        import os
        cookie_path = os.path.join(os.path.dirname(__file__), "cookies.txt")
        if os.path.exists(cookie_path):
            transcript_list = YouTubeTranscriptApi.list_transcripts(video_id, cookies=cookie_path)
        else:
            transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
        segments = None

        # Priority 1: Manual English transcript
        try:
            t = transcript_list.find_manually_created_transcript(["en", "en-US", "en-GB"])
            segments = t.fetch()
            logger.info("[transcript] Using manual English transcript")
        except Exception:
            pass

        # Priority 2: Auto-generated English
        if not segments:
            try:
                t = transcript_list.find_generated_transcript(["en", "en-US", "en-GB"])
                segments = t.fetch()
                logger.info("[transcript] Using auto-generated English transcript")
            except Exception:
                pass

        # Priority 3: Any available transcript
        if not segments:
            try:
                for t in transcript_list:
                    try:
                        segments = t.fetch()
                        logger.info(f"[transcript] Using {t.language_code} transcript")
                        break
                    except Exception:
                        continue
            except Exception:
                pass

        if not segments:
            raise ValueError("NO_TRANSCRIPT")

        text = _segments_to_text(segments)
        if len(text) < 100:
            raise ValueError("NO_TRANSCRIPT")

        _cache_set(video_id, text)
        logger.info(f"[transcript] Success: {len(text)} chars")
        return {"text": text, "video_id": video_id}

    except ValueError:
        raise

    except (TranscriptsDisabled, VideoUnavailable):
        raise ValueError("NO_TRANSCRIPT")

    except NoTranscriptFound:
        raise ValueError("NO_TRANSCRIPT")

    except Exception as e:
        logger.error(f"[transcript] Unexpected error: {e}")
        raise ValueError("FETCH_FAILED")