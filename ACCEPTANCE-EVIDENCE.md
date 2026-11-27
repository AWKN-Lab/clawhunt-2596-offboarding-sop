# 验收证据（S3-SOP-035，ClawHunt #2596）

样品仓：https://github.com/AWKN-Lab/clawhunt-2596-offboarding-sop（公开仓，main 分支）。
一键复跑：`bash setup.sh` → `SELFTEST: PASS`。
环境：Python 3.12.3，pytest 9.2.0，标准库引擎，不连真实库。

## AC1：sop-lint 检查通过，导入后可以成功发布

- `python3 scripts/sop_lint.py` → `SOP-LINT: PASS`（exit 0，见 `evidence/sop-lint-20261127.log`）
- `publish_template` 在 lint 通过时返回 `{"status": "published", "template_id": "S3-SOP-035"}`；缺 cancel_on、触发事件写错、第⑤步缺条件、第⑦步缺完成规则时 lint 各报对应错误且拒绝发布（`tests/test_ac1_lint.py` 7 项）

## AC2：虚构的 staff.offboarding_started 事件生成实例，第①步派给该员工所在会所的运营主管

- `start_instance` 生成实例，第①步状态 pending，指派人为同会所（site-a）的运营主管李主管（虚构）
- 反向用例：另一会所（site-b）的运营主管建实例被拒（“运营主管必须与离职员工在同一会所”）；非主管角色被拒（“第①步只派给运营主管”）
- 清单预填：会员企业 3（含 1 条同类待办）、线索 2、商机 2、进行中的 SOP 待办 1、负责的知识文档 1，每条都有 `/handover/staff-001/...` 明细链接（`tests/test_ac2_assignment.py` 4 项）

## AC3：第④步执行后被交接员工名下未完成待办数为 0（测试）

- 执行前 3 条未完成待办；`execute_step4` 后为 0，转交 9 次（6 项交接 + 3 条待办），`transferred_count == 9`
- 他人待办（staff-999）不受影响，仍为 pending、无接手人
- 某类别无人接手时，该类待办留在原处并计入遗留（`tests/test_ac3_bulk_transfer.py` 3 项）

## AC4：未启用企业微信时第⑤步自动跳过（测试）

- `wechat_work_enabled=False` 时第⑤步状态为 `skipped`，其余步骤仍为 pending
- `wechat_work_enabled=True` 时第⑤步为 pending（`tests/test_ac4_wechat_skip.py` 2 项）

## AC5：遗留未转交数大于 0 时第⑦步无法完成（测试）

- 遗留 6 项时 `complete_step7` 抛错“遗留未转交数大于 0”，第⑦步仍为 pending
- 只剩 1 项遗留时抛错“剩余 1 项”，同样无法完成
- 遗留 0 项时完成，返回 `{"status": "completed", "remaining": 0}`（`tests/test_ac5_completion_gate.py` 3 项）

## 测试总结果

- `python3 -m pytest -q` → `22 passed in 0.58s`（见 `evidence/pytest-20261127.log`）
- 分布：AC1 7 项、AC2 4 项、AC3 3 项、AC4 2 项、AC5 3 项、模板结构 3 项

## 变异自证

- `python3 scripts/mutation_check.py` → `MUTATION CHECK: PASS`（见 `evidence/mutation-20261127.log`）
- A 相原样全量：22 passed in 0.54s
- B 相变异 1（第④步只计数、不改待办状态）：AC3 文件 `2 failed, 1 passed`，变红
- B 相变异 2（遗留未转交数恒返回 0）：AC5 文件 `2 failed, 1 passed`，变红
- C 相：引擎源文件 SHA256 变异前后一致 `f2764205d09927f8e9767590d25291cdeaf50eed4686c42d341269adc7b64b9a`，原样全量 22 passed in 0.41s
- 实测修掉的问题：`pick_test_py` 对不存在的 `.venv/bin/python` 直接 subprocess 会抛 FileNotFoundError，CI run 45989184484 因此失败；已改为候选不存在时跳过（见 `scripts/mutation_check.py` 注释），无 venv 的临时副本实测 `MUTATION CHECK: PASS`

## 一键自测

- `bash setup.sh` → `SELFTEST: PASS`（sop-lint + pytest + 变异自证 + MANIFEST 核验，见 `evidence/setup-20261127.log`）
- MANIFEST：`sha256sum -c MANIFEST` 全 OK
