"""Generate an offline Android 6 AudioManager source candidate, never a boot patch."""
from pathlib import Path
import re
import sys

SIGNATURE = ".method private querySoundEffectsEnabled(I)Z"
BODY = """    .registers 5

    :try_start_zl1
    invoke-direct {p0}, Landroid/media/AudioManager;->getContext()Landroid/content/Context;
    move-result-object v0
    if-eqz v0, :off_zl1
    invoke-virtual {v0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;
    move-result-object v0
    const-string v1, "sound_effects_enabled"
    const/4 v2, 0x0
    invoke-static {v0, v1, v2, p1}, Landroid/provider/Settings$System;->getIntForUser(Landroid/content/ContentResolver;Ljava/lang/String;II)I
    move-result v0
    :try_end_zl1
    .catch Ljava/lang/RuntimeException; {:try_start_zl1 .. :try_end_zl1} :catch_zl1
    const/4 v1, 0x1
    if-ne v0, v1, :off_zl1
    return v1

    :catch_zl1
    move-exception v0
    :off_zl1
    const/4 v0, 0x0
    return v0
"""


def patch(text):
    if re.findall(r"(?m)^\.class .*", text) != [".class public Landroid/media/AudioManager;"]:
        raise ValueError("wrong class")
    if text.count(SIGNATURE) != 1 or ".method private getContext()Landroid/content/Context;" not in text:
        raise ValueError("unexpected AudioManager methods")
    start = text.index(SIGNATURE + "\n") + len(SIGNATURE) + 1
    end = text.index(".end method", start)
    ops = [s.strip() for s in text[start:end].splitlines()
           if s.strip() and not s.strip().startswith((".line ", ".param ", ".prologue"))]
    if ops != [".registers 3", "const/4 v0, 0x0", "return v0"]:
        raise ValueError("expected original disabled setting query")
    return text[:start] + BODY + text[end:]


if __name__ == "__main__":
    data = patch(Path(sys.argv[1]).read_text())
    with Path(sys.argv[2]).open("x") as out:
        out.write(data)
