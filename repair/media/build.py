"""Run on sheng-flash with M1 system tree and X720 026S raw system image."""
from pathlib import Path
import hashlib
import re
import subprocess
import xml.etree.ElementTree as ET

out = Path('repair/media')
out.mkdir(exist_ok=True)
profiles = 'media_profiles.xml'
policy = 'audio_policy.conf'
files = {
    profiles: ('1185e38ed707230bd5647e10da80725bf73e767c74f76f95a70270cde0c18edc',
               'e1f63fc5c54f65d20c7fc20695a75a33e18c824aaba62a442a342f4a49fc1a7e'),
    policy: ('7b129995c6acecaeb3b5d7024a5fa044c5b1d2df9a0aa1bdb14fee2fa4f56c70',
             '6baaf42025d0d33ecf96cb69baa051a90ba6f7f20d85cf9c6965593d355320d1'),
}

def digest(b):
    return hashlib.sha256(b).hexdigest()

for name, (m1_hash, eui_hash) in files.items():
    base = (Path('work/m1/system/etc')/name).read_bytes()
    stock = subprocess.check_output(['debugfs','-R','cat /etc/'+name,'repair/eui.raw'])
    if (digest(base), digest(stock)) != (m1_hash, eui_hash):
        raise ValueError(name)
    if name == profiles:
        # Keep the M1 rear high aliases at 1080p; users may select 4K explicitly.
        rear, front = base.split(b'<CamcorderProfiles cameraId="1"')
        for quality in (b'high', b'timelapsehigh'):
            pattern = rb'<EncoderProfile quality="'+quality+rb'".*?</EncoderProfile>'
            match = re.findall(pattern, front, re.S)
            replacement = re.findall(pattern, stock.split(b'<CamcorderProfiles cameraId="1"')[1], re.S)
            assert len(match) == len(replacement) == 1
            front = front.replace(match[0], replacement[0])
        result = (rear+b'<CamcorderProfiles cameraId="1"'+front).replace(b'46000000',b'42000000')
        a, b = ET.fromstring(base), ET.fromstring(result)
        assert len(list(a.iter())) == len(list(b.iter()))
        changes = [(x.tag,k,x.get(k),y.get(k)) for x,y in zip(a.iter(),b.iter())
                   for k in set(x.attrib)|set(y.attrib) if x.get(k)!=y.get(k)]
        assert len(changes) == 11 and all(t in ('Video','VideoEncoderCap') for t,*_ in changes)
        for node in b.findall('CamcorderProfiles'):
            for q in ('high','timelapsehigh'):
                v = node.find("EncoderProfile[@quality='%s']/Video" % q)
                assert [v.get(k) for k in ('width','height','bitRate')] == ['1920','1080','20000000']
    else:
        # 026S primary output policy; preserve identical microphone definitions.
        assert base.split(b'    inputs {',1)[1] == stock.split(b'    inputs {',1)[1]
        assert stock.count(b'AUDIO_DEVICE_OUT_PROXY') == base.count(b'AUDIO_DEVICE_OUT_PROXY') + 2
        result = stock
    (out/('zl1-'+name)).write_bytes(result)
    print(name, digest(result))
