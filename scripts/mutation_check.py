#!/usr/bin/env python3
"""变异自证：证明测试真能抓住实现里的错，不是摆设。

A 相：原样跑全量 pytest，必须全过。
B 相：往临时副本里注两个变异，各跑对应的 AC 测试文件，必须变红——
  变异 1：第④步批量转交改成“只计数、不改状态”，AC3 测试必须失败；
  变异 2：遗留未转交数恒返回 0，AC5 测试必须失败。
C 相：删临时副本，核对引擎源文件 SHA256 与变异前一致，再跑全量一次，必须全过。

任何一相不符合预期即 exit 1。只改临时副本，不动本仓文件。
"""
from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENGINE = ROOT / "src" / "sop_engine.py"
SKIP_DIRS = {".git", ".venv", "__pycache__", ".pytest_cache", "evidence"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=300)


def copy_tree(dst: Path) -> None:
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)


def pick_test_py() -> str:
    """优先用 .venv 里的解释器（setup.sh 也是这条线），都没有才用当前解释器。

    候选不存在时直接跳过：CI 机上没有 .venv，subprocess 跑不存在的路径会抛
    FileNotFoundError（run 45989184484 实测），不能只看 returncode。
    """
    candidates = [ROOT / ".venv" / "bin" / "python", Path(sys.executable)]
    for candidate in candidates:
        if not Path(candidate).is_file():
            continue
        proc = subprocess.run([str(candidate), "-c", "import pytest"],
                              capture_output=True, timeout=60)
        if proc.returncode == 0:
            return str(candidate)
    return sys.executable


def main() -> int:
    test_py = pick_test_py()
    before = sha256(ENGINE)

    print("=== A 相：原样全量 ===")
    a = run([test_py, "-m", "pytest", "-q"], ROOT)
    print(a.stdout.strip().splitlines()[-1] if a.stdout.strip() else a.stderr.strip())
    if a.returncode != 0:
        print("MUTATION CHECK: FAIL（A 相原样未通过）")
        return 1

    print("=== B 相：变异 1（第④步只计数、不改状态）===")
    with tempfile.TemporaryDirectory(prefix="sop-mut1-") as tmp:
        dst = Path(tmp) / "repo"
        copy_tree(dst)
        engine = dst / "src" / "sop_engine.py"
        text = engine.read_text(encoding="utf-8")
        old = '            todo.assignee = new_owner\n            todo.status = "transferred"'
        assert text.count(old) == 1, "变异 1 锚点未命中（恰好 1 处）"
        engine.write_text(text.replace(old, '            todo.assignee = new_owner\n            todo.status = "pending"'), encoding="utf-8")
        b1 = run([test_py, "-m", "pytest", "-q", "tests/test_ac3_bulk_transfer.py"], dst)
        tail = (b1.stdout.strip().splitlines() or [""]) [-1]
        print(tail)
        if b1.returncode == 0:
            print("MUTATION CHECK: FAIL（变异 1 未变红：AC3 测试没抓住第④步假转交）")
            return 1

    print("=== B 相：变异 2（遗留未转交数恒为 0）===")
    with tempfile.TemporaryDirectory(prefix="sop-mut2-") as tmp:
        dst = Path(tmp) / "repo"
        copy_tree(dst)
        engine = dst / "src" / "sop_engine.py"
        text = engine.read_text(encoding="utf-8")
        old = '    return sum(1 for item in instance.items if not item.transferred)'
        assert text.count(old) == 1, "变异 2 锚点未命中（恰好 1 处）"
        engine.write_text(text.replace(old, '    return 0'), encoding="utf-8")
        b2 = run([test_py, "-m", "pytest", "-q", "tests/test_ac5_completion_gate.py"], dst)
        tail = (b2.stdout.strip().splitlines() or [""]) [-1]
        print(tail)
        if b2.returncode == 0:
            print("MUTATION CHECK: FAIL（变异 2 未变红：AC5 测试没抓住遗留数恒 0）")
            return 1

    print("=== C 相：源文件未动 + 原样全量 ===")
    if sha256(ENGINE) != before:
        print("MUTATION CHECK: FAIL（引擎源文件 SHA256 变了）")
        return 1
    print(f"引擎源文件 SHA256 变异前后一致 {before}")
    c = run([test_py, "-m", "pytest", "-q"], ROOT)
    print(c.stdout.strip().splitlines()[-1] if c.stdout.strip() else c.stderr.strip())
    if c.returncode != 0:
        print("MUTATION CHECK: FAIL（C 相原样未通过）")
        return 1

    print("MUTATION CHECK: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
