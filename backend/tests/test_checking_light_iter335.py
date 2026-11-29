"""Phase 2 pocket A3: the Checking screen's light list (?light=true) carries the same entries, order and counts as the full list,
and each light entry is exactly the full entry cut down to the card / search / filter / popup-header fields (Drive files stay whole)."""
import pytest
from auth_session_helper import BASE_URL, login_session

from routers.transactions import PENDING_LIGHT_KEYS

PEOPLE = [("ST7301", "9111107301"), ("ST7301", "9111107303"), ("WA2606", "9111102607"), ("NI0901", "9111100903"), ("FU1750", "9017532522")]
READS = [{}, {"module": "payments"}, {"module": "labour_register"}, {"module": "uploaded_files"}, {"search": "te"}, {"include_legacy": "true"}]


def pair(s, params):
    full = s.get(f"{BASE_URL}/api/checking/pending", params=params, timeout=120)
    light = s.get(f"{BASE_URL}/api/checking/pending", params={**params, "light": "true"}, timeout=120)
    assert full.status_code == light.status_code == 200, (full.status_code, light.status_code, params)
    return full, light


@pytest.mark.parametrize("code,phone", PEOPLE)
def test_light_list_is_the_full_list_cut_down(code, phone):
    s = login_session(code, phone)
    for params in READS:
        full, light = pair(s, params)
        f, g = full.json(), light.json()
        assert [(e["_module"], e["id"]) for e in f["entries"]] == [(e["_module"], e["id"]) for e in g["entries"]], params
        for key in ("total", "types", "legacy_total", "capped", "cap"):
            assert f[key] == g[key], (key, params)
        for fe, ge in zip(f["entries"], g["entries"]):
            if fe["_module"] == "uploaded_files":
                assert ge == fe
            else:
                assert ge == {k: v for k, v in fe.items() if k in PENDING_LIGHT_KEYS}, (fe["_module"], fe["id"])
        if f["entries"]:
            assert len(light.content) <= len(full.content)


def test_light_list_is_much_smaller_for_the_big_company():
    s = login_session("ST7301", "9111107301")
    full, light = pair(s, {})
    assert len(full.json()["entries"]) > 500
    assert len(light.content) < 0.4 * len(full.content), (len(light.content), len(full.content))


def test_light_list_keeps_the_same_right():
    s = login_session("ST7301", "9111107302")  # site supervisor without the Checking right
    for params in ({}, {"light": "true"}):
        assert s.get(f"{BASE_URL}/api/checking/pending", params=params, timeout=60).status_code == 403
