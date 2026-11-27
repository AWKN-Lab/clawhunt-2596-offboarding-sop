"""模板结构与第③、⑥步：7 步齐全、触发与取消事件正确、说明字数与停用检查。"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from sop_engine import (SOPError, add_handover_note, confirm_read,  # noqa: E402
                        deactivate_account, start_instance)


def test_template_has_seven_steps_with_owner_and_due(template):
    steps = template["steps"]
    assert [s["id"] for s in steps] == [1, 2, 3, 4, 5, 6, 7]
    assert template["trigger"]["event"] == "staff.offboarding_started"
    assert template["trigger"]["bind_object"] == "staff"
    assert template["cancel_on"] == "staff.offboarding_cancelled"
    assert template["owner_role"] == "运营主管"
    assert template["metric"] == "交接完成天数"
    for step in steps:
        assert step["owner_role"] and step["due"]
    assert steps[5]["owner_role"] == "系统管理员"  # 第⑥步
    assert steps[2]["owner_role"] == "离职员工"  # 第③步


def test_key_item_note_shorter_than_50_rejected(template, leaver, supervisor, items, todos):
    inst = start_instance(template, leaver, supervisor, wechat_work_enabled=False,
                          todos=todos, items=items)
    with pytest.raises(SOPError, match="不少于 50 字"):
        add_handover_note(inst, "item-m1", "客户很重要。")
    long_note = "虚构会员企业 A 的续约谈判已到报价阶段，联系人是虚构的王经理，报价单在知识库里，本月内须回访确认续约意向。"
    assert len(long_note) >= 50
    add_handover_note(inst, "item-m1", long_note)
    confirm_read(inst, "item-m1")
    item = next(i for i in inst.items if i.item_id == "item-m1")
    assert item.note == long_note and item.reader_confirmed is True


def test_step6_requires_all_three_checks(template, leaver, supervisor, items, todos):
    inst = start_instance(template, leaver, supervisor, wechat_work_enabled=False,
                          todos=todos, items=items)
    assert deactivate_account(inst, account_disabled=True, mfa_unbound=True,
                              permissions_revoked=False) is False
    assert inst.step_states[6] == "pending"
    assert deactivate_account(inst, account_disabled=True, mfa_unbound=True,
                              permissions_revoked=True) is True
    assert inst.step_states[6] == "done"
