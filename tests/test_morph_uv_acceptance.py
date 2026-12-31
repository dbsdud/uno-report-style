# -*- coding: utf-8 -*-
"""이슈 #4 인수 테스트 — `python lint.py` 로 직접 실행해도 형태소 검사까지 수행한다.

네트워크를 쓰지 않는다. `kiwipiepy` 가 없는 Python 은 import 를 막아 재현하고,
`uv` 는 받은 명령을 현재 Python 으로 실행하는 대역으로 바꾼다.
"""
import os
import subprocess
import sys

import morph
import pytest
from conftest import STYLE_ASSETS

LINT = STYLE_ASSETS / "lint.py"
MORPH_ONLY = "경로를 막으면 검사가 중단된다.\n"   # 형태소 검사만 보고하는 위반

FAKE_UV = """#!/bin/sh
unset PYTHONPATH
while [ "$1" != python ]; do shift; done
shift
exec "{python}" "$@"
"""


def run_without_kiwi(tmp_path, text, uv=None):
    blocked = tmp_path / "blocked"
    blocked.mkdir()
    (blocked / "kiwipiepy.py").write_text("raise ImportError\n", encoding="utf-8")
    path = tmp_path / "bin"
    path.mkdir()
    if uv:
        (path / "uv").write_text(uv, encoding="utf-8")
        (path / "uv").chmod(0o755)
    (tmp_path / "초안.md").write_text(text, encoding="utf-8")
    env = {**os.environ, "PYTHONPATH": str(blocked), "PATH": str(path)}
    return subprocess.run(
        [sys.executable, str(LINT), "초안.md"], cwd=tmp_path, env=env,
        capture_output=True, text=True, encoding="utf-8",
    )


@pytest.mark.skipif(os.name == "nt", reason="uv 대역이 셸 스크립트다")
@pytest.mark.skipif(not morph.available(), reason="kiwipiepy 없음")
def test_given_uv_without_kiwipiepy_when_run_directly_then_morphology_is_checked(tmp_path):
    out = run_without_kiwi(tmp_path, MORPH_ONLY, FAKE_UV.format(python=sys.executable))
    assert out.returncode == 1, out.stdout + out.stderr
    assert "[형태]" in out.stdout
    assert "수행하지 않았다" not in out.stdout


def test_given_neither_uv_nor_kiwipiepy_when_run_directly_then_rest_is_checked_with_guidance(tmp_path):
    out = run_without_kiwi(tmp_path, "검사 레시피가 확정됐다.\n")
    assert out.returncode == 1, out.stdout + out.stderr
    assert "됐다 → 되었다" in out.stdout
    assert "수행하지 않았다" in out.stdout
    assert "https://docs.astral.sh/uv/" in out.stdout
