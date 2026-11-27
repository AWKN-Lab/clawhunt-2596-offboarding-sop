"""AC4：未启用企业微信时第⑤步自动跳过（测试）。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from sop_engine import start_instance  # noqa: E402


def test_step5_skipped_when_wechat_disabled(template, leaver, supervisor, items, todos):
    inst = start_instance(template, leaver, supervisor, wechat_work_enabled=False,
                          todos=todos, items=items)
    assert inst.step_states[5] == "skipped"
    # 其余步骤不受影响，仍是待办
    assert inst.step_states[1] == "pending"
    assert inst.step_states[4] == "pending"
    assert inst.step_states[7] == "pending"


def test_step5_pending_when_wechat_enabled(template, leaver, supervisor, items, todos):
    inst = start_instance(template, leaver, supervisor, wechat_work_enabled=True,
                          todos=todos, items=items)
    assert inst.step_states[5] == "pending"
