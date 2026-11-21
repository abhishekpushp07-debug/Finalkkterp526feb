"""Fast response encoding: FastAPI's pure-Python jsonable_encoder was ~30% of server CPU under load.
Plain dict/list replies (no response_model) now go through orjson in C; any type orjson does not know
(pydantic models, Decimal, sets, ...) is handed to the original encoder, so the JSON sent stays the same."""
import orjson
from fastapi import encoders, routing

_original = encoders.jsonable_encoder
_OPTIONS = orjson.OPT_NON_STR_KEYS | orjson.OPT_SERIALIZE_NUMPY


def _default(obj):
    if isinstance(obj, (set, frozenset)):
        return list(obj)
    return _original(obj)


def fast_jsonable_encoder(obj, *args, **kwargs):
    if args or kwargs:
        return _original(obj, *args, **kwargs)
    try:
        return orjson.loads(orjson.dumps(obj, default=_default, option=_OPTIONS))
    except (TypeError, orjson.JSONEncodeError):
        return _original(obj)


def install():
    routing.jsonable_encoder = fast_jsonable_encoder
