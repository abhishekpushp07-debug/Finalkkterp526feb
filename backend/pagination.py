"""
Pagination utilities — cursor-based pagination with opaque cursors.
Implements the Pagination Contract v1.
"""
import base64, json, hashlib, time
from typing import Optional


def encode_cursor(last_sort_value, last_id: str, sort_by: str, sort_dir: str, filters_hash: str) -> str:
    """Encode pagination state into an opaque cursor string."""
    payload = {
        "sv": str(last_sort_value) if last_sort_value is not None else "",
        "id": last_id,
        "sb": sort_by,
        "sd": sort_dir,
        "fh": filters_hash,
    }
    return base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode()


def decode_cursor(cursor: str) -> Optional[dict]:
    """Decode an opaque cursor string back into pagination state."""
    try:
        payload = json.loads(base64.urlsafe_b64decode(cursor.encode()))
        return {
            "last_sort_value": payload["sv"],
            "last_id": payload["id"],
            "sort_by": payload["sb"],
            "sort_dir": payload["sd"],
            "filters_hash": payload["fh"],
        }
    except Exception:
        return None


def make_filters_hash(filters: dict) -> str:
    """Create a stable hash of current filter state to prevent mixing cursors across filters."""
    canonical = json.dumps(filters, sort_keys=True, default=str)
    return hashlib.md5(canonical.encode()).hexdigest()[:8]


def build_cursor_query(cursor_data: dict, sort_by: str, sort_dir: str):
    """Build MongoDB query condition for cursor-based pagination."""
    if not cursor_data:
        return {}

    last_sv = cursor_data["last_sort_value"]
    last_id = cursor_data["last_id"]

    # For string sort values, use string comparison
    if sort_dir == "desc":
        return {
            "$or": [
                {sort_by: {"$lt": last_sv}},
                {sort_by: last_sv, "id": {"$lt": last_id}},
            ]
        }
    else:
        return {
            "$or": [
                {sort_by: {"$gt": last_sv}},
                {sort_by: last_sv, "id": {"$gt": last_id}},
            ]
        }


def build_sort_spec(sort_by: str, sort_dir: str):
    """Build MongoDB sort specification with stable tie-breaker on id."""
    direction = -1 if sort_dir == "desc" else 1
    return [(sort_by, direction), ("id", direction)]


def clamp_limit(limit: int, default: int = 50, maximum: int = 200) -> int:
    """Clamp limit to safe range."""
    if limit < 1:
        return default
    return min(limit, maximum)


def build_page_response(
    data: list,
    total_count: int,
    limit: int,
    sort_by: str,
    sort_dir: str,
    filters_hash: str,
    key_field: str = "id",
    sort_value_field: str = None,
) -> dict:
    """Build the standard page response object."""
    has_more = len(data) == limit and total_count > limit
    next_cursor = None

    if has_more and data:
        last_item = data[-1]
        sv_field = sort_value_field or sort_by
        next_cursor = encode_cursor(
            last_sort_value=last_item.get(sv_field, ""),
            last_id=last_item.get(key_field, ""),
            sort_by=sort_by,
            sort_dir=sort_dir,
            filters_hash=filters_hash,
        )

    return {
        "limit": limit,
        "next_cursor": next_cursor,
        "has_more": has_more,
        "total_count": total_count,
    }


def build_meta(request_id: str, start_time: float, db_time_ms: float = 0, query_count: int = 0, resp_bytes: int = 0) -> dict:
    """Build the standard meta response object."""
    return {
        "request_id": request_id,
        "server_time_ms": round((time.perf_counter() - start_time) * 1000),
        "db_time_ms": round(db_time_ms),
        "query_count": query_count,
        "resp_bytes": resp_bytes,
    }
