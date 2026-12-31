# -*- coding: utf-8 -*-
"""이슈 #3 인수 테스트 — 도해(SVG) 안의 문장형 제목 · 부제를 보고한다.

사용자가 쓰는 방식대로 파일을 만들어 `python lint.py <파일>` 로 검사한다.
"""
import json
import subprocess
import sys

import pytest
from conftest import STYLE_ASSETS

pytest.importorskip("kiwipiepy")   # 없으면 일부 검사 미수행으로 종료 코드가 달라진다

LINT = STYLE_ASSETS / "lint.py"

# 기존 치환 · 형태 규칙에는 걸리지 않는 문구라서, 보고되면 문장형이 이유다.
SENTENCE_SVG = """\
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 200">
  <text x="20" y="30">밤에는 정해진 조건으로 대신한다</text>
  <text x="20" y="60">낮과 밤의 순서는 같다. 낮에는 사람이 확인하고, 밤에는 정해진 조건으로 대신한다.</text>
  <text x="20" y="120">사람 확인</text>
</svg>
"""
SENTENCE_LINES = {2, 3}

NOUN_SVG = """\
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 200">
  <text x="20" y="30">낮과 밤의 운영 순서</text>
  <text x="20" y="120">사람 확인</text>
  <text x="320" y="120"><tspan x="320">정해진 조건</tspan><tspan x="320" dy="20">자동 확인</tspan></text>
</svg>
"""

HTML_HEAD = """\
<!DOCTYPE html>
<html lang="ko">
<head><meta charset="utf-8"><title>운영 보고서</title></head>
<body>
<h1>운영 보고서</h1>
<figure>
"""
HTML_TAIL = "</figure>\n</body>\n</html>\n"


def run_lint(path, *options):
    return subprocess.run(
        [sys.executable, str(LINT), path.name, *options], cwd=path.parent,
        capture_output=True, text=True, encoding="utf-8",
    )


def findings(path, text):
    """파일을 검사해 종료 코드와 보고 목록을 돌려준다."""
    path.write_text(text, encoding="utf-8")
    out = run_lint(path, "--json")
    assert out.returncode in (0, 1), out.stdout + out.stderr
    return out.returncode, json.loads(out.stdout)["findings"]


def test_given_svg_with_sentence_title_and_subtitle_when_linted_then_locations_are_reported(tmp_path):
    """Given 문장형 제목 · 부제가 있는 SVG, When lint.py 로 검사, Then 해당 위치만 보고."""
    code, found = findings(tmp_path / "도해.svg", SENTENCE_SVG)
    assert {(f["path"], f["line"], f["tier"]) for f in found} == {
        ("도해.svg", line, "제목") for line in SENTENCE_LINES}
    assert code == 1


def test_given_same_figure_inside_html_when_linted_then_reported_identically(tmp_path):
    """Given 같은 도해가 든 HTML 보고서, When lint.py 로 검사, Then 줄 위치만 옮겨 똑같이 보고."""
    offset = HTML_HEAD.count("\n")
    svg_code, in_svg = findings(tmp_path / "도해.svg", SENTENCE_SVG)
    html_code, in_html = findings(tmp_path / "보고서.html", HTML_HEAD + SENTENCE_SVG + HTML_TAIL)
    assert {f["line"] for f in in_html if f["tier"] == "제목"} == {
        line + offset for line in SENTENCE_LINES}
    assert in_html == [
        {**f, "path": "보고서.html", "line": f["line"] + offset} for f in in_svg]
    assert html_code == svg_code == 1


def test_given_svg_with_only_noun_titles_and_labels_when_linted_then_nothing_is_reported(tmp_path):
    """Given 명사형 제목과 라벨만 있는 SVG, When lint.py 로 검사, Then 보고 없음."""
    figure = tmp_path / "도해.svg"
    figure.write_text(NOUN_SVG, encoding="utf-8")
    out = run_lint(figure)
    assert out.returncode == 0, out.stdout + out.stderr
    assert "위반 없음" in out.stdout
