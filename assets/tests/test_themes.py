"""Kiểm tra bộ giao diện màu mắt (rs_app/src/themes.py): đủ token, đạt tương phản, không lẫn với màu tăng/giảm."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "rs_app"))
from src import themes  # noqa: E402

EYES = [t for t in themes.theme_ids() if t != themes.DEFAULT]
MODES = ("light", "dark")
CASES = [(t, m) for t in EYES for m in MODES]


def _grounds(t):
    return [t["bg"], t["card"], t["subtle"], t["sidebar"]]


def test_has_16_eye_themes_plus_default():
    assert len(EYES) == 16
    assert themes.theme_ids()[0] == themes.DEFAULT


@pytest.mark.parametrize("theme_id,mode", CASES + [(themes.DEFAULT, m) for m in MODES])
def test_same_token_keys_as_default(theme_id, mode):
    assert set(themes.tokens(theme_id, mode)) == set(themes.tokens(themes.DEFAULT, mode))


def test_default_theme_unchanged():
    t = themes.tokens(themes.DEFAULT, "light")
    assert (t["bg"], t["primary"], t["accent"], t["text"]) == ("#F4F6F9", "#14305A", "#0D9468", "#0F1E36")
    t = themes.tokens(themes.DEFAULT, "dark")
    assert (t["bg"], t["primary"], t["accent"], t["text"]) == ("#0B111E", "#3B82F6", "#10B981", "#E6ECF5")


@pytest.mark.parametrize("theme_id,mode", CASES)
def test_text_contrast(theme_id, mode):
    t = themes.tokens(theme_id, mode)
    assert min(themes.contrast(t["text"], g) for g in _grounds(t)) >= 7.0
    assert min(themes.contrast(t["muted"], g) for g in _grounds(t)) >= 4.5


@pytest.mark.parametrize("theme_id,mode", CASES)
def test_primary_usable_as_text_and_button(theme_id, mode):
    t = themes.tokens(theme_id, mode)
    assert min(themes.contrast(t["primary"], g) for g in _grounds(t)) >= 4.5
    assert themes.contrast(t["on_primary"], t["primary"]) >= 4.5
    assert min(themes.contrast(t["accent"], g) for g in _grounds(t)) >= 3.0


@pytest.mark.parametrize("theme_id,mode", CASES)
def test_mode_matches_lightness(theme_id, mode):
    t = themes.tokens(theme_id, mode)
    assert (themes.luminance(t["bg"]) < 0.2) == (mode == "dark")


@pytest.mark.parametrize("theme_id,mode", CASES)
def test_up_down_fixed_and_distinct_from_primary(theme_id, mode):
    t = themes.tokens(theme_id, mode)
    base = themes.tokens(themes.DEFAULT, mode)
    assert (t["up"], t["dn"]) == (base["up"], base["dn"])
    if themes.saturation(t["primary"]) < 0.3:     # màu chính ngả xám: không lẫn với xanh/đỏ của giá
        return
    for sig in (t["up"], t["dn"]):
        d = abs(themes.hue(t["primary"]) - themes.hue(sig)) % 360
        assert min(d, 360 - d) >= 15, f"{theme_id}/{mode}: màu chính quá gần màu tăng/giảm"


@pytest.mark.parametrize("theme_id,mode", CASES)
def test_pattern_and_iris_css(theme_id, mode):
    pat = themes.pattern_css(theme_id, mode)
    assert pat != "none" and "gradient" in pat and "url(" not in pat
    assert "conic-gradient" in themes.iris_css(theme_id, mode)


def test_default_has_no_pattern_and_valid_fallback():
    assert themes.pattern_css(themes.DEFAULT, "light") == "none"
    assert themes.valid("khong-co") == themes.DEFAULT
    assert themes.valid(None) == themes.DEFAULT


def test_chart_palette_starts_with_theme_colors():
    t = themes.tokens("violet", "dark")
    pal = themes.chart_palette("violet", "dark")
    assert pal[:2] == [t["primary"], t["accent"]] and len(pal) >= 6
    assert themes.chart_palette(themes.DEFAULT, "dark") == themes.BASE_PALETTE
