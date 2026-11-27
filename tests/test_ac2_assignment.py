"""AC2：虚构的 staff.offboarding_started 事件生成实例，第①步派给该员工所在会所的运营主管。"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from sop_engine import SOPError, build_checklist, start_instance  # noqa: E402


def test_instance_step1_assigned_to_site_supervisor(template, leaver, supervisor, items, todos):
    inst = start_instance(template, leaver, supervisor, wechat_work_enabled=False,
                          todos=todos, items=items)
    assert inst.step_states[1] == "pending"
    assert inst.site_supervisor.staff_id == supervisor.staff_id
    assert inst.site_supervisor.site_id == leaver.site_id
    assert inst.site_supervisor.role == "运营主管"


def test_instance_rejected_for_other_site_supervisor(template, leaver, other_site_supervisor, items, todos):
    with pytest.raises(SOPError, match="同一会所"):
        start_instance(template, leaver, other_site_supervisor, wechat_work_enabled=False,
                       todos=todos, items=items)


def test_instance_rejected_when_assignee_not_supervisor(template, leaver, items, todos):
    plain = type(leaver)(staff_id="staff-103", name="赵员工", site_id="site-a", site_name="会所甲")
    with pytest.raises(SOPError, match="只派给运营主管"):
        start_instance(template, leaver, plain, wechat_work_enabled=False,
                       todos=todos, items=items)


def test_checklist_prefill_counts_match_fixture(template, leaver, supervisor, items, todos):
    inst = start_instance(template, leaver, supervisor, wechat_work_enabled=False,
                          todos=todos, items=items)
    checklist = build_checklist(inst)
    # 会员企业：2 项 + 1 条同类待办（todo-1）= 3；线索：1 项 + 1 待办 = 2；
    # 商机：1 项 + 1 待办 = 2；SOP 待办：1 项；知识文档：1 项
    assert checklist["会员企业"]["count"] == 3
    assert checklist["线索"]["count"] == 2
    assert checklist["商机"]["count"] == 2
    assert checklist["进行中的 SOP 待办"]["count"] == 1
    assert checklist["负责的知识文档"]["count"] == 1
    # 每条都有明细链接
    for category, block in checklist.items():
        assert len(block["links"]) == block["count"]
        assert all(link.startswith("/handover/staff-001/") for link in block["links"])
