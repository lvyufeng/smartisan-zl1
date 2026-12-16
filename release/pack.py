"""Private ZL1 ZIP builder/validator. Run inside the remote build directory."""
import hashlib
import sys
import zipfile
from pathlib import Path

CHUNK = 1024**3
BLOCK = 2**21
META = 'META-INF/com/google/android/'
parts = ['system.img.'+str(i) for i in range(4)]
names = ['boot.img', *parts, META+'update-binary', META+'updater-script', 'SHA256SUMS']
BOOT = '57aebc6cd3005eec79c26a588cfc3b1f0b31900143f2a96510abacedc8657aec'


def require(test, why):
    if not test:
        raise ValueError(why)


def build(path):
    # Keep a conventional 32-bit ZIP even when central directory starts past 2 GiB.
    zipfile.ZIP64_LIMIT = (1 << 32)-2
    with zipfile.ZipFile(path, 'x', zipfile.ZIP_DEFLATED, allowZip64=False, compresslevel=2) as z:
        z.write('boot.img')
        digest = hashlib.sha256()
        with open('system.img','rb') as src:
            for name in parts:
                with z.open(name, 'w') as dst:
                    for _ in range(CHUNK//BLOCK):
                        buf = src.read(BLOCK)
                        require(len(buf)==BLOCK, 'short system')
                        digest.update(buf)
                        dst.write(buf)
            require(not src.read(1), 'large system')
        z.write('update-binary', META+'update-binary')
        z.writestr(META+'updater-script', '# ZL1 DVT1 shell installer\n')
        z.writestr('SHA256SUMS', f'{BOOT}  boot.img\n{digest.hexdigest()}  system.img\n')


def verify(path):
    with zipfile.ZipFile(path) as z:
        require(sorted(z.namelist())==sorted(names), 'missing/duplicate/unexpected members')
        require(all(x.extract_version < 45 and x.compress_type in (0,8)
                    for x in z.infolist()), 'unsupported ZIP format')
        require(z.getinfo('boot.img').file_size==36597760, 'boot length')
        for name in names[-3:]:
            require(z.getinfo(name).file_size<65536, 'oversize metadata')
        boot=z.read('boot.img')
        require(boot.startswith(b'ANDROID!') and hashlib.sha256(boot).hexdigest()==BOOT, 'boot')
        require(z.read(META+'update-binary')==Path('update-binary').read_bytes(), 'installer')
        require(z.read(META+'updater-script')==b'# ZL1 DVT1 shell installer\n','marker')
        digest=hashlib.sha256()
        for name in parts:
            require(z.getinfo(name).file_size==CHUNK, 'chunk length')
            with z.open(name) as src:
                while buf:=src.read(BLOCK):
                    if name==parts[0] and src.tell()==len(buf):
                        require(buf[1080:1082]==b'\x53\xef','ext4')
                    digest.update(buf)
        require(z.read('SHA256SUMS')==f'{BOOT}  boot.img\n{digest.hexdigest()}  system.img\n'.encode(),'digest')
        with open('system.img','rb') as f:
            require(hashlib.file_digest(f,'sha256').digest()==digest.digest(), 'source mismatch')
        print('verified',path,digest.hexdigest())


if __name__=='__main__':
    if sys.argv[1]=='build':
        build(sys.argv[2])
    elif sys.argv[1]!='verify':
        raise SystemExit('usage: pack.py build|verify archive.zip')
    verify(sys.argv[2])
