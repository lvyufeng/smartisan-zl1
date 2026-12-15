from pathlib import Path
import hashlib
p=Path('work/compat/init.qcom.post_boot.sh').read_bytes()
assert hashlib.sha256(p).hexdigest()=='4a5b87abdcf39691538a7cbecb61b13c0ec8bf97cdd3e4103e36ea408252c44b'
i=p.index(b'0:1324800 2:1324800')
j=p.index(b'/proc/sys/kernel/sched_freq_inc_notify',i)
s=p[i:j].replace(b'2:1324800',b'2:1209600').replace(b'echo 40 > /sys/module/cpu_boost/parameters/input_boost_ms',b'echo 34 > /sys/module/cpu_boost/parameters/input_boost_ms').replace(b'45 > /proc/sys/kernel/sched_upmigrate',b'50 > /proc/sys/kernel/sched_upmigrate')
assert b'echo 34' in s and b'echo 50' in s
Path('repair/balanced.sh').write_bytes(p[:i]+s+p[j:])
