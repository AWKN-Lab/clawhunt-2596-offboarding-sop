"""虚构夹具：全部是编造的测试数据，不出现真实个人信息或企业信息。"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from sop_engine import HandoverItem, Staff, Todo, load_template  # noqa: E402


@pytest.fixture(scope="session")
def template():
    return load_template()


@pytest.fixture()
def leaver():
    # 离职员工（虚构）
    return Staff(staff_id="staff-001", name="张三", site_id="site-a", site_name="会所甲")


@pytest.fixture()
def supervisor():
    # 该员工所在会所的运营主管（虚构）
    return Staff(staff_id="staff-101", name="李主管", site_id="site-a",
                 site_name="会所甲", role="运营主管")


@pytest.fixture()
def other_site_supervisor():
    # 另一会所的运营主管（虚构）：派给她就是派错会所
    return Staff(staff_id="staff-102", name="王主管", site_id="site-b",
                 site_name="会所乙", role="运营主管")


@pytest.fixture()
def items():
    return [
        HandoverItem(item_id="item-m1", category="会员企业", title="虚构会员企业 A", is_key=True),
        HandoverItem(item_id="item-m2", category="会员企业", title="虚构会员企业 B"),
        HandoverItem(item_id="item-l1", category="线索", title="虚构线索 L-01"),
        HandoverItem(item_id="item-o1", category="商机", title="虚构在途商机 O-01", is_key=True),
        HandoverItem(item_id="item-t1", category="进行中的 SOP 待办", title="虚构待办 T-01"),
        HandoverItem(item_id="item-k1", category="负责的知识文档", title="虚构知识文档 K-01"),
    ]


@pytest.fixture()
def todos(leaver):
    return [
        Todo(todo_id="todo-1", title="跟进虚构会员企业 A 续约", category="会员企业",
             owner_staff_id=leaver.staff_id),
        Todo(todo_id="todo-2", title="回访虚构线索 L-01", category="线索",
             owner_staff_id=leaver.staff_id),
        Todo(todo_id="todo-3", title="推进虚构在途商机 O-01", category="商机",
             owner_staff_id=leaver.staff_id),
        # 别人的待办：第④步不该动它
        Todo(todo_id="todo-9", title="他人待办（不应被转交）", category="会员企业",
             owner_staff_id="staff-999"),
    ]
