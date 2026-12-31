# -*- coding: utf-8 -*-
"""qa.py 의 카드형 배치 검출 (design.md §4.8). class 이름이 아니라 렌더된 모양으로 판정한다."""
import pytest
from test_build_e2e import have_chromium

qa = pytest.importorskip("qa")

pytestmark = [pytest.mark.e2e,
              pytest.mark.skipif(not have_chromium(), reason="chromium 이 필요하다")]

FRAME = "border:1px solid #ccc;padding:20px"
FILL = "background:#f5f5f7;padding:20px"
BAR = "border-left:3px solid #0066cc;padding:20px"
RULES = "border-top:1px solid #ccc;border-bottom:1px solid #ccc;padding:20px"


@pytest.fixture(scope="module")
def page():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b.new_page(viewport={"width": 1280, "height": 900})
        b.close()


def measure(page, *styles, wrap="{}"):
    items = "".join(f'<div style="{s}"><p>항목 {i}</p></div>' for i, s in enumerate(styles))
    page.set_content(f"<body style='background:#fff'><section>{wrap.format(items)}</section></body>")
    return page.evaluate(qa.BOX_JS)


@pytest.mark.parametrize("style", [FRAME, FILL, "box-shadow:0 1px 4px #999;padding:20px"])
def test_repeated_boxes_are_reported(page, style):
    assert len(measure(page, style, style)["repeated"][0]) == 2


def test_boxes_in_separate_grid_columns_are_reported(page):
    col = f'<div><div style="{FRAME}"><p>항목</p></div></div>'
    page.set_content(f'<section style="display:grid;grid-template-columns:1fr 1fr">{col}{col}</section>')
    assert page.evaluate(qa.BOX_JS)["repeated"]


def test_left_bar_is_reported_even_once(page):
    assert measure(page, BAR)["bars"]


@pytest.mark.parametrize("styles", [(FRAME,), (RULES, RULES), ("background:#fff;padding:20px",) * 2])
def test_single_box_rules_and_plain_blocks_pass(page, styles):
    assert measure(page, *styles) == {"bars": [], "repeated": []}


CARD = f'<div style="{FRAME}"><p>항목</p></div>'
PILL = '<span style="display:inline-block;border:1px solid;border-radius:99px;padding:2px 9px">실측</span>'


@pytest.mark.parametrize("html", [
    "<section><h2>절</h2>" + f'<section style="{FRAME}">항목</section>' * 3 + "</section>",
    f'<section><div style="{FILL}">{CARD * 3}</div></section>',
    f'<table><tr><td>{CARD}</td><td>{CARD}</td></tr></table>',
    f"<p>{PILL} {PILL}</p>",
    '<div style="background:#000;color:#fff;padding:20px">항목</div>' * 2,
], ids=["section-cards", "panel-and-cards", "cards-in-table", "pills", "black-fill"])
def test_other_card_shapes_are_reported(page, html):
    page.set_content(html)
    assert page.evaluate(qa.BOX_JS)["repeated"]


@pytest.mark.parametrize("html", [
    f"<h2>하나</h2>{CARD}<h2>둘</h2>{CARD}",
    '<div style="border-left:2px solid #ccc;padding:20px">둘째 단</div>',
    f'<div style="visibility:hidden">{CARD * 2}</div>',
    '<div style="background:color-mix(in srgb,red 0%,transparent);padding:20px">글</div>' * 2,
    "<math style='border:1px solid;display:block;width:200px;height:40px'><mi>x</mi></math>" * 2,
], ids=["one-per-heading", "column-divider", "hidden", "transparent-mix", "mathml"])
def test_legitimate_shapes_pass(page, html):
    page.set_content(html)
    assert page.evaluate(qa.BOX_JS) == {"bars": [], "repeated": []}


def test_nested_box_counts_once(page):
    page.set_content(f'<section><div style="{FRAME}"><div style="{FRAME}"><p>안쪽</p></div></div></section>')
    assert page.evaluate(qa.BOX_JS)["repeated"] == []
