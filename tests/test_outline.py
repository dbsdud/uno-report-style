# -*- coding: utf-8 -*-
"""개조식 검사(--outline)와 카드 금지."""
import pytest
from conftest import ASSETS, CSS, read
from lint import lint


def outline(text, html=False):
    return [f.rule_id for f in lint(text, rules=[], html=html, use_morph=False, outline=True)]


@pytest.mark.parametrize("text", [
    "- 계측 시간 900 → 590초로 단축",
    "- 인수 테스트 18개 통과 확인됨.",
    "- 판정 기준을 정정함\n- 재측정 예정",
    "- 착수 시점 확정 필요\n- 계측 소요\n- 열 수 과다",      # 요 · 다로 끝나는 명사
    "원인은 판정 기준의 불일치다. 기준을 통일하였다.",
    "- `완료했다`",
    "```\n- 실행한다\n```",
])
def test_outline_accepts(text):
    assert outline(text) == []


@pytest.mark.parametrize("text", [
    "- 계측 시간을 단축하였다.",
    "- 계측 시간을 단축하였다",
    "- 범위를 조정한 결과다",
    "1. 결과를 확인합니다.",
    "- 계측 시간을\n  크게 단축하였다.",
])
def test_outline_reports_sentence_items(text):
    assert outline(text) == ["KRS-O-ITEM"]


def test_outline_reports_long_prose():
    assert outline("하나를 확인하였다. 둘을 확인하였다.\n셋을 확인하였다.") == ["KRS-O-PARA"]


def test_outline_separates_paragraphs():
    assert outline("하나다. 둘이다.\n\n셋이다. 넷이다.") == []


def test_outline_is_opt_in():
    assert lint("- 단축하였다.", rules=[], use_morph=False) == []


def test_no_card_components():
    import figures
    assert not hasattr(figures, "fig_cards")
    for path in CSS.glob("*.css"):
        assert ".metric" not in read(path) and "oncard" not in read(path)
    assert "카드형 배치" in read(ASSETS / "qa.py")
