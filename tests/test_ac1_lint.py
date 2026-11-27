"""AC1：sop-lint 检查通过，导入后可以成功发布。"""
import copy
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from sop_engine import lint_template, publish_template  # noqa: E402


def test_lint_passes_on_shipped_template(template):
    assert lint_template(template) == []


def test_publish_succeeds_after_lint(template):
    result = publish_template(template)
    assert result == {"status": "published", "template_id": "S3-SOP-035"}


def test_lint_cli_exits_zero():
    root = Path(__file__).resolve().parent.parent
    proc = subprocess.run(
        [sys.executable, "scripts/sop_lint.py"], cwd=root,
        capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0
    assert "SOP-LINT: PASS" in proc.stdout


def test_lint_fails_without_cancel_on(template):
    bad = copy.deepcopy(template)
    del bad["cancel_on"]
    errors = lint_template(bad)
    assert any("cancel_on" in e for e in errors)
    with pytest.raises(Exception, match="sop-lint 未通过"):
        publish_template(bad)


def test_lint_fails_with_wrong_event(template):
    bad = copy.deepcopy(template)
    bad["trigger"]["event"] = "staff.joined"
    assert any("staff.offboarding_started" in e for e in lint_template(bad))


def test_lint_fails_when_step5_not_conditional(template):
    bad = copy.deepcopy(template)
    del bad["steps"][4]["condition"]
    assert any("第⑤步" in e for e in lint_template(bad))


def test_lint_fails_when_step7_rule_missing(template):
    bad = copy.deepcopy(template)
    bad["steps"][6]["completion_rule"] = "主管看心情确认"
    assert any("第⑦步" in e for e in lint_template(bad))
