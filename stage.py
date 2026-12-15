"""Offline Android 6 port inventory. Run under /srv/zl1 on sheng-flash."""
from pathlib import Path
import gzip, hashlib, json, re, shutil, struct, subprocess, zipfile

def digest(path, algo):
    with path.open("rb") as f:
        return hashlib.file_digest(f, algo).hexdigest()

def check(path, expected, algo="sha256"):
    if digest(path, algo) != expected:
        raise ValueError(path)

def ramdisk(boot):
    if boot[:8] != b'ANDROID!':
        raise ValueError("unsupported boot header")
    k, _, n, _, _, _, _, page = struct.unpack_from("<8I", boot, 8)
    off = page + (k + page - 1) // page * page
    raw = gzip.decompress(boot[off:off+n])
    pos = 0
    out = {}
    while raw[pos:pos+6] == b'070701':
        size = int(raw[pos+54:pos+62],16)
        namesize = int(raw[pos+94:pos+102],16)
        start = pos+110
        name = raw[start:start+namesize-1].decode().removeprefix('./')
        if name == 'TRAILER!!!':
            return out
        start = (start+namesize+3)&~3
        out[name] = raw[start:start+size]
        pos = (start+size+3)&~3
    raise ValueError('bad cpio')

def inventory(tag, boot):
    files = ramdisk(boot)
    print(tag, len(files), [n for n in files if n.startswith('fstab.')])
    for name,data in files.items():
        if re.fullmatch(r'(fstab\.[\w.-]+|init[\w.-]*\.rc|default.prop|file_contexts)',name):
            (Path('audit')/(tag+'.'+name)).write_bytes(data)
    return files

def extract(z,name,path):
    with z.open(name) as src, path.open('xb') as dst:
        shutil.copyfileobj(src,dst,1024*1024)

def main():
    Path('audit').mkdir(exist_ok=True)
    check(Path('m1.zip'),'cc97fb2923bc979da962ce442ed2855154af54dafdbfaea94507c821d9400802')
    with zipfile.ZipFile('m1.zip') as z:
        inventory('m1',z.read('boot.img'))
        (Path('audit')/'m1.build.prop').write_bytes(z.read('system/build.prop'))
        entries = {f.filename[7:]:f.file_size for f in z.infolist() if f.filename.startswith('system/') and not f.is_dir()}
        Path('audit/m1.json').write_text(json.dumps(entries,indent=1))
    if not Path('x720.zip').exists():
        return
    check(Path('x720.zip'),'d4102b339c120996b35f0bd1804ecd11','md5')
    with zipfile.ZipFile('x720.zip') as z:
        members = {Path(n).name:n for n in z.namelist()}
        inventory('x720',z.read(members['boot.img']))
        if not Path('eui.raw').exists():
            tmp=Path('eui.sparse')
            extract(z,members['system.img'],tmp)
            with tmp.open('rb') as f:
                magic=f.read(4)
            if magic == bytes.fromhex('3aff26ed'):
                subprocess.run(['simg2img',str(tmp),'eui.raw.tmp'],check=True)
                Path('eui.raw.tmp').rename('eui.raw')
                tmp.unlink()
            else:
                tmp.rename('eui.raw')
    prop=subprocess.check_output(['debugfs','-R','cat /build.prop','eui.raw'])
    if b'ro.build.version.sdk=23' not in prop.splitlines():
        raise ValueError("incompatible platform")
    Path('audit/x720.build.prop').write_bytes(prop)
    for line in prop.decode(errors='replace').splitlines():
        if line.startswith(('ro.build.fingerprint=', 'ro.product.model=', 'ro.build.version.release=')):
            print(line)
    print('EUI system bytes',Path('eui.raw').stat().st_size)

if __name__ == '__main__':
    main()
