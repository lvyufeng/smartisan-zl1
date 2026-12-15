from pathlib import Path
p=Path('smali38/com/letv/android/remotecontrol/RMApplication.smali')
s=p.read_text()
start=s.index('    :goto_5d\n    invoke-direct {p0}, Lcom/letv/android/remotecontrol/RMApplication;->initChipInfo()')
end=s.index('    invoke-virtual {v1, v2}, Lcom/letv/android/remotecontrol/irbiz/entity/PlatformParams;->setIrPlatName',start)
assert ':zl1_other' not in s
s=s[:start]+'''    :goto_5d
    const-string v2, "le_zl1"
    sget-object v3, Landroid/os/Build;->DEVICE:Ljava/lang/String;
    invoke-virtual {v2, v3}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v2
    if-eqz v2, :zl1_other
    const/4 v2, 0x1
    invoke-virtual {v1, v2}, Lcom/letv/android/remotecontrol/irbiz/entity/PlatformParams;->setLetvPhone(Z)V
    sget-object v2, Lcom/letv/android/remotecontrol/irbiz/entity/CHIP_INFO;->UEI:Lcom/letv/android/remotecontrol/irbiz/entity/CHIP_INFO;
    goto :zl1_done
    :zl1_other
'''+s[start+len('    :goto_5d\n'):end]+'''    :zl1_done
'''+s[end:]
p.write_text(s)
