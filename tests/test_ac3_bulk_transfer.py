"""AC3：第④步执行后被交接员工名下未完成待办数为 0（测试）。"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from sop_engine import assign_handover_person, execute_step4, start_instance  # noqa: E402


def _instance_with_assignees(template, leaver, supervisor, items, todos):
    inst = start_instance(template, leaver, supervisor, wechat_work_enabled=False,
                          todos=todos, items=items)
    # 第②步：按类别分配接手人（虚构人名）
    assign_handover_person(inst, "item-m1", "接手人甲")
    assign_handover_person(inst, "item-m2", "接手人甲")
    assign_handover_person(inst, "item-l1", "接手人乙")
    assign_handover_person(inst, "item-o1", "接手人甲")
    assign_handover_person(inst, "item-t1", "接手人乙")
    assign_handover_person(inst, "item-k1", "接手人丙")
    return inst


def test_pending_todos_zero_after_step4(template, leaver, supervisor, items, todos):
    inst = _instance_with_assignees(template, leaver, supervisor, items, todos)
    assert len(inst.pending_todos_of(leaver.staff_id)) == 3
    transferred = execute_step4(inst)
    assert len(inst.pending_todos_of(leaver.staff_id)) == 0
    assert inst.step_states[4] == "done"
    # 6 项交接 + 3 条待办 = 9 次转交
    assert transferred == 9
    assert inst.transferred_count == 9


def test_other_staff_todos_untouched(template, leaver, supervisor, items, todos):
    inst = _instance_with_assignees(template, leaver, supervisor, items, todos)
    execute_step4(inst)
    other = [t for t in inst.todos if t.owner_staff_id == "staff-999"]
    assert len(other) == 1 and other[0].status == "pending" and other[0].assignee is None


def test_category_without_assignee_keeps_todo_pending(template, leaver, supervisor, items, todos):
    inst = start_instance(template, leaver, supervisor, wechat_work_enabled=False,
                          todos=todos, items=items)
    # 只给会员企业、线索、SOP 待办、知识文档分配接手人，商机类别无人接手
    assign_handover_person(inst, "item-m1", "接手人甲")
    assign_handover_person(inst, "item-m2", "接手人甲")
    assign_handover_person(inst, "item-l1", "接手人乙")
    assign_handover_person(inst, "item-t1", "接手人乙")
    assign_handover_person(inst, "item-k1", "接手人丙")
    execute_step4(inst)
    remaining = inst.pending_todos_of(leaver.staff_id)
    assert len(remaining) == 1
    assert remaining[0].todo_id == "todo-3"  # 商机类待办留在原处，变成遗留
