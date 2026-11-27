"""员工离职交接 SOP 模板最小样品引擎（S3-SOP-035）。

只用标准库，不连真实库、不调真实接口；待办批量转交与 CRM 负责人变更
以内存桩代替，接口名见模板第④步。示例数据全部虚构，不出现客户名称。
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

TEMPLATE_PATH = Path(__file__).resolve().parent.parent / "sop" / "templates" / "offboarding.json"

MIN_NOTE_LEN = 50
CATEGORIES = ("会员企业", "线索", "商机", "进行中的 SOP 待办", "负责的知识文档")


class SOPError(Exception):
    """模板校验 / 实例流转失败（调用方按消息文案核对，不吞异常）。"""


def load_template(path: str | Path = TEMPLATE_PATH) -> dict:
    """读模板 JSON；文件不存在或 JSON 非法时直接抛错，不返回空模板。"""
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise SOPError("模板顶层必须是 JSON 对象")
    return data


def lint_template(template: dict) -> list[str]:
    """sop-lint 的规则本体：返回错误清单，空清单即通过。

    每条规则都对应模板里一个写死字段，改掉字段必有一条报错，
    这是变异自证能变红的前提。
    """
    errors: list[str] = []
    if template.get("template_id") != "S3-SOP-035":
        errors.append("template_id 必须是 S3-SOP-035")
    trigger = template.get("trigger") or {}
    if trigger.get("event") != "staff.offboarding_started":
        errors.append("触发 event 必须是 staff.offboarding_started")
    if trigger.get("bind_object") != "staff":
        errors.append("绑定对象必须是 staff")
    if template.get("owner_role") != "运营主管":
        errors.append("主责岗位必须是运营主管")
    if template.get("cancel_on") != "staff.offboarding_cancelled":
        errors.append("cancel_on 必须是 staff.offboarding_cancelled")
    if not template.get("metric"):
        errors.append("度量口径 metric 不能为空")
    steps = template.get("steps")
    if not isinstance(steps, list) or len(steps) != 7:
        errors.append("步骤必须是恰好 7 步的列表")
        return errors
    for index, step in enumerate(steps, start=1):
        if step.get("id") != index:
            errors.append(f"第 {index} 步的 id 必须是 {index}")
        if not step.get("name"):
            errors.append(f"第 {index} 步缺少 name")
        if not step.get("owner_role"):
            errors.append(f"第 {index} 步缺少 owner_role")
        if not step.get("due"):
            errors.append(f"第 {index} 步缺少 due")
    step1 = steps[0]
    if "清单已核对" not in (step1.get("checks") or []):
        errors.append("第①步检查项必须含“清单已核对”")
    if set(step1.get("prefill") or []) != set(CATEGORIES):
        errors.append("第①步系统预填必须覆盖 5 类：会员企业、线索、商机、进行中的 SOP 待办、负责的知识文档")
    step3 = steps[2]
    if not any("不少于 50 字" in o for o in (step3.get("outputs") or [])):
        errors.append("第③步输出必须要求交接说明不少于 50 字")
    step4 = steps[3]
    interfaces = step4.get("interfaces") or []
    if not any("待办批量转交" in i for i in interfaces):
        errors.append("第④步必须调用待办批量转交接口")
    if not any("CRM 负责人变更" in i for i in interfaces):
        errors.append("第④步必须调用 CRM 负责人变更接口")
    step5 = steps[4]
    condition = step5.get("condition") or {}
    if condition.get("requires") != "wechat_work_enabled":
        errors.append("第⑤步必须是条件步骤：requires=wechat_work_enabled")
    if "自动跳过" not in (condition.get("skip_when") or ""):
        errors.append("第⑤步必须写明未启用时自动跳过")
    step6 = steps[5]
    for check in ("账号已停用", "二次验证已解绑", "导出与审批权限已回收"):
        if check not in (step6.get("checks") or []):
            errors.append(f"第⑥步检查项缺少“{check}”")
    step7 = steps[6]
    if "遗留未转交数必须为 0 才能完成" not in (step7.get("completion_rule") or ""):
        errors.append("第⑦步完成规则必须是“遗留未转交数必须为 0 才能完成”")
    return errors


def publish_template(template: dict) -> dict:
    """导入后发布：lint 有错就拒绝发布，不带病上线。"""
    errors = lint_template(template)
    if errors:
        raise SOPError("sop-lint 未通过，拒绝发布：" + "; ".join(errors))
    return {"status": "published", "template_id": template["template_id"]}


@dataclass
class Staff:
    staff_id: str
    name: str
    site_id: str
    site_name: str
    role: str = "员工"


@dataclass
class Todo:
    todo_id: str
    title: str
    category: str
    owner_staff_id: str
    status: str = "pending"  # pending / transferred / done
    assignee: str | None = None


@dataclass
class HandoverItem:
    item_id: str
    category: str
    title: str
    is_key: bool = False
    assignee: str | None = None
    note: str = ""
    reader_confirmed: bool = False
    transferred: bool = False


@dataclass
class Instance:
    template: dict
    staff: Staff
    site_supervisor: Staff
    wechat_work_enabled: bool
    todos: list[Todo] = field(default_factory=list)
    items: list[HandoverItem] = field(default_factory=list)
    step_states: dict[int, str] = field(default_factory=dict)
    transferred_count: int = 0

    def pending_todos_of(self, staff_id: str) -> list[Todo]:
        return [t for t in self.todos if t.owner_staff_id == staff_id and t.status == "pending"]


def build_checklist(instance: Instance) -> dict:
    """第①步：系统预填交接清单——每类给数量与明细链接（虚构链接）。"""
    checklist: dict[str, dict] = {}
    for category in CATEGORIES:
        cat_items = [i for i in instance.items if i.category == category]
        cat_todos = [t for t in instance.todos if t.category == category and t.owner_staff_id == instance.staff.staff_id]
        entries = [{"id": i.item_id, "title": i.title} for i in cat_items]
        entries += [{"id": t.todo_id, "title": t.title} for t in cat_todos]
        checklist[category] = {
            "count": len(entries),
            "links": [f"/handover/{instance.staff.staff_id}/{e['id']}" for e in entries],
            "entries": entries,
        }
    return checklist


def start_instance(template: dict, staff: Staff, site_supervisor: Staff,
                   *, wechat_work_enabled: bool,
                   todos: list[Todo] | None = None,
                   items: list[HandoverItem] | None = None) -> Instance:
    """虚构的 staff.offboarding_started 事件生成实例。

    第①步派给该员工所在会所的运营主管：主管须与员工同 site 且角色为运营主管，
    否则拒绝建实例（派错会所 / 派给非主管都建不起来）。
    """
    errors = lint_template(template)
    if errors:
        raise SOPError("模板未通过 sop-lint，无法生成实例：" + "; ".join(errors))
    if site_supervisor.site_id != staff.site_id:
        raise SOPError("运营主管必须与离职员工在同一会所")
    if site_supervisor.role != "运营主管":
        raise SOPError("第①步只派给运营主管")
    instance = Instance(
        template=template,
        staff=staff,
        site_supervisor=site_supervisor,
        wechat_work_enabled=wechat_work_enabled,
        todos=list(todos or []),
        items=list(items or []),
    )
    instance.step_states = {i: "pending" for i in range(1, 8)}
    # 第⑤步是条件步骤：未启用企业微信时生成实例即自动跳过。
    if not wechat_work_enabled:
        instance.step_states[5] = "skipped"
    return instance


def assign_handover_person(instance: Instance, item_id: str, assignee: str) -> None:
    """第②步：按清单类别分配接手人，可多人（同一类别可分给不同人）。"""
    for item in instance.items:
        if item.item_id == item_id:
            item.assignee = assignee
            return
    raise SOPError(f"清单里没有 {item_id}")


def add_handover_note(instance: Instance, item_id: str, note: str) -> None:
    """第③步：重点会员与在途商机的交接说明不少于 50 字；非重点项不强制字数。"""
    for item in instance.items:
        if item.item_id == item_id:
            if item.is_key and len(note) < MIN_NOTE_LEN:
                raise SOPError(f"重点项 {item_id} 的交接说明不少于 50 字，当前 {len(note)} 字")
            item.note = note
            return
    raise SOPError(f"清单里没有 {item_id}")


def confirm_read(instance: Instance, item_id: str) -> None:
    """第③步：接手人确认已阅。"""
    for item in instance.items:
        if item.item_id == item_id:
            item.reader_confirmed = True
            return
    raise SOPError(f"清单里没有 {item_id}")


def execute_step4(instance: Instance) -> int:
    """第④步：执行批量转交（内存桩：待办批量转交 + CRM 负责人变更）。

    有接手人的交接项标记已转交；离职员工名下未完成待办按类别转给对应接手人。
    无接手人的类别留待原处——它会变成遗留未转交，挡住第⑦步。
    """
    transferred = 0
    assignee_by_category: dict[str, str] = {}
    for item in instance.items:
        if item.assignee and not item.transferred:
            item.transferred = True
            transferred += 1
            assignee_by_category.setdefault(item.category, item.assignee)
    for todo in instance.pending_todos_of(instance.staff.staff_id):
        new_owner = assignee_by_category.get(todo.category)
        if new_owner:
            todo.assignee = new_owner
            todo.status = "transferred"
            transferred += 1
    instance.transferred_count += transferred
    instance.step_states[4] = "done"
    return transferred


def deactivate_account(instance: Instance, *, account_disabled: bool,
                       mfa_unbound: bool, permissions_revoked: bool) -> bool:
    """第⑥步：账号停用与权限回收，三项检查全过才算完成。"""
    ok = account_disabled and mfa_unbound and permissions_revoked
    if ok:
        instance.step_states[6] = "done"
    return ok


def remaining_untransferred(instance: Instance) -> int:
    """遗留未转交数：清单里尚未标记已转交的项数。"""
    return sum(1 for item in instance.items if not item.transferred)


def complete_step7(instance: Instance) -> dict:
    """第⑦步：主管确认。遗留未转交数大于 0 时无法完成，直接抛错。"""
    remaining = remaining_untransferred(instance)
    if remaining > 0:
        raise SOPError(f"遗留未转交数大于 0（剩余 {remaining} 项），第⑦步无法完成")
    instance.step_states[7] = "done"
    return {"status": "completed", "remaining": 0,
            "handover_days_metric": "交接完成天数"}
