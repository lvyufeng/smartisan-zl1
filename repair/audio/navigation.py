"""Offline companion for framework_click.py. Only supports the inspected 6.1.3 policy."""
from pathlib import Path
import hashlib
import sys

BASE = "697a92ed3a553b13f7d36cc7ddf4236e7f3a238419fa21fd270b07f8d0d76205"
METHOD = ".method public interceptKeyBeforeQueueing(Landroid/view/KeyEvent;I)I"
POINT = "    if-eqz v25, :cond_131\n\n    .line 6684\n"
# v25 already requires virtual key down, repeat count zero. Both temporary
# registers are re-initialized by the original haptic feedback code.
CALL = """
    move-object/from16 v0, p0
    move/from16 v2, v17
    invoke-static {v0, v2}, Lcom/android/server/policy/Zl1KeyClick;->post(Lcom/android/server/policy/PhoneWindowManager;I)V
"""


def patch(source):
    if hashlib.sha256(source.encode()).hexdigest() != BASE:
        raise ValueError("unexpected PhoneWindowManager source")
    start = source.index(METHOD)
    end = source.index(".end method", start)
    method = source[start:end]
    if method.count(POINT) != 1 or '.local v17, "keyCode":I' not in method:
        raise ValueError("unexpected virtual key branch")
    return source[:start] + method.replace(POINT, POINT + CALL) + source[end:]


if __name__ == "__main__":
    data = patch(Path(sys.argv[1]).read_text())
    out = Path(sys.argv[2])
    out.mkdir()
    (out / "PhoneWindowManager.smali").write_text(data)
    (out / "Zl1KeyClick.smali").write_bytes(Path(__file__).with_name("Zl1KeyClick.smali").read_bytes())
