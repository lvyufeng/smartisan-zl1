"""Carry RC2's native-only app fixes into baksmali 2.2.5 output before ART rebuild."""
import hashlib
from pathlib import Path
import sys

SOURCES = {
    "SlideBar$6.smali": "b5403c29106383764bc181524340a5fba72c06ea9a995a53d46b46b0d4b96786",
    "UsbModeChooserActivity.smali": "bd9133702547c72ccb3e637de54f49d538546c71dcfb9d3a8ddfabd2e1200eb8",
    "KeyguardQuickCharge.smali": "2b0b39422df135a97890d98e343e527d7b8ba848849525f89e2684e72e2c9e16",
}


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"unexpected occurrence count for {old}")
    return text.replace(old, new)


def charge(text):
    start = text.index(".method private adjustStepAnimation(II)V")
    end = text.index(".end method", start)
    # p1 == 100 here. Both branches must reach the existing quit call.
    adjust = once(text[start:end], "if-eqz v0, :cond_20", """if-nez v0, :zl1_quit
    invoke-virtual {p0, p1}, Lcom/smartisanos/keyguard/KeyguardQuickCharge;->updateBatteryBaseImage(I)V
    :zl1_quit""")
    text = text[:start] + adjust + text[end:]
    start = text.index(".method private capturePredictPowerProperty(")
    end = text.index(".end method", start)
    capture = once(text[start:end], "    :cond_56\n", """    :cond_56
    iget v1, p1, Lcom/smartisanos/keyguard/KeyguardQuickCharge$PowerProperty;->capacityNow:I
    const/16 v2, 0x64
    if-ne v1, v2, :zl1_check_current
    const/4 v0, 0x0
    goto :zl1_adjust
    :zl1_check_current
    iget v3, p1, Lcom/smartisanos/keyguard/KeyguardQuickCharge$PowerProperty;->currentNow:I
    if-gez v3, :zl1_check_error
    goto :zl1_calculate
    :zl1_check_error
    const v2, 0x9c40
    if-ne v3, v2, :zl1_positive
    const/16 v2, 0x64
    goto :zl1_calculate
    :zl1_positive
    const/16 v2, 0x64
    const/4 v0, 0x0
    const/4 v1, -0x1
    goto :zl1_adjust
    :zl1_calculate
""")
    capture = once(capture, "    .line 655", "    :zl1_adjust\n    .line 655")
    # v1 is capacity (0..100) or -1 for the 15s resample marker; v2 stays 100.
    capture = once(capture, "const/16 v4, 0x1388", """if-gez v1, :zl1_normal_delay
    const/16 v4, 0x3a98
    goto :zl1_schedule
    :zl1_normal_delay
    const/16 v4, 0x1388
    if-ne v1, v2, :zl1_schedule
    const v4, 0xea60
    :zl1_schedule""")
    return text[:start] + capture + text[end:]


def transform(name, data):
    if hashlib.sha256(data).hexdigest() != SOURCES.get(name):
        raise ValueError(f"unknown RC2 source: {name}")
    text = data.decode()
    if name == "SlideBar$6.smali":
        return once(text, "invoke-virtual {v0}, Lcom/smartisanos/keyguard/SlideBar;->zoomOut()V", "nop")
    if name == "UsbModeChooserActivity.smali":
        # Only the null function row (0x7f0b0c6d). Leave RNDIS and restrictions intact.
        return once(text, "if-eqz v2, :cond_6d", "nop")
    return charge(text)


if __name__ == "__main__":
    source = Path(sys.argv[1])
    result = transform(source.name, source.read_bytes())
    with Path(sys.argv[2]).open("xb") as output:
        output.write(result.encode())
