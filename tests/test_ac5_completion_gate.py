"""AC5：遗留未转交数大于 0 时第⑦步无法完成（测试）。"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from sop_engine import (SOPError, assign_handover_person, complete_step7,  # noqa: E402
                        execute_step4, remaining_untransferred, start_instance)


def test_step7_blocked_when_remaining_positive(template, leaver, supervisor, items, todos):
    inst = start_instance(template, leaver, supervisor, wechat_work_enabled=False,
                          todos=todos, items=items)
    assert remaining_untransferred(inst) == 6
    with pytest.raises(SOPError, match="遗留未转交数大于 0"):
        complete_step7(inst)
    assert inst.step_states[7] == "pending"


def test_step7_blocked_when_only_one_item_left(template, leaver, supervisor, items, todos):
    inst = start_instance(template, leaver, supervisor, wechat_work_enabled=False,
                          todos=todos, items=items)
    for item_id in ("item-m1", "item-m2", "item-l1", "item-o1", "item-t1"):
        assign_handover_person(inst, item_id, "接手人甲")
    # item-k1（知识文档）无人接手，执行第④步后仍遗留 1 项
    execute_step4(inst)
    assert remaining_untransferred(inst) == 1
    with pytest.raises(SOPError, match="剩余 1 项"):
        complete_step7(inst)


def test_step7_completes_when_remaining_zero(template, leaver, supervisor, items, todos):
    inst = start_instance(template, leaver, supervisor, wechat_work_enabled=False,
                          todos=todos, items=items)
    for item in items:
        assign_handover_person(inst, item.item_id, "接手人甲")
    execute_step4(inst)
    assert remaining_untransferred(inst) == 0
    result = complete_step7(inst)
    assert result["status"] == "completed"
    assert result["remaining"] == 0
    assert inst.step_states[7] == "done"
