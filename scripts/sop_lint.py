#!/usr/bin/env python3
"""sop-lint：校验 sop/templates/offboarding.json，通过即 exit 0。

用法：python3 scripts/sop_lint.py [模板路径]
默认校验本仓 sop/templates/offboarding.json。
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from sop_engine import lint_template, load_template  # noqa: E402


def main(argv: list[str]) -> int:
    path = Path(argv[1]) if len(argv) > 1 else (
        Path(__file__).resolve().parent.parent / "sop" / "templates" / "offboarding.json"
    )
    try:
        template = load_template(path)
    except Exception as exc:  # 文件缺失 / JSON 非法都算 lint 失败
        print(f"SOP-LINT: FAIL ({exc})")
        return 1
    errors = lint_template(template)
    if errors:
        print("SOP-LINT: FAIL")
        for error in errors:
            print(f"  - {error}")
        return 1
    print("SOP-LINT: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
