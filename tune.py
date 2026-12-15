from pathlib import Path
src=Path('work/m1/system/etc/init.qcom.post_boot.sh').read_bytes()
for orig,updated in [
    ('19000 1400000:39000 1700000:19000 2100000:79000','19000 1400000:39000 1700000:59000 2100000:79000'),
    ('85 1500000:90 1800000:70 2100000:95','85 1500000:90 1800000:92 2100000:95'),
    ('79000 > /sys/devices/system/cpu/cpu2/cpufreq/interactive/max_freq_hysteresis','39000 > /sys/devices/system/cpu/cpu2/cpufreq/interactive/max_freq_hysteresis')]:
    assert src.count(orig.encode())==1,orig
    src=src.replace(orig.encode(),updated.encode())
Path('work/compat/init.qcom.post_boot.sh').write_bytes(src)
