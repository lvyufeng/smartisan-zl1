"""Read only selected OTA metadata, never run the updater."""
import io, subprocess, zipfile
URL = 'https://dl2.smartisan.com/ota/M1/surabaya/6.1.3/20190823/6.1.3-201908231156-user-sur-af7ff9a104.zip'
SIZE = 1566561450
class Remote(io.RawIOBase):
    pos = 0
    def tell(self): return self.pos
    def seekable(self): return True
    def seek(self,n,whence=0):
        self.pos = [0,self.pos,SIZE][whence]+n
        return self.pos
    def read(self,n=-1):
        end = min(SIZE,self.pos+n) if n>=0 else SIZE
        if end<=self.pos: return b''
        if not (getattr(self,'start',SIZE)<=self.pos and end<=self.start+len(self.buf)):
            last=min(SIZE,max(end,self.pos+32768))
            self.buf=subprocess.check_output(['curl','-fsSL','--retry','2','--max-time','40','-r',f'{self.pos}-{last-1}',URL])
            assert len(self.buf)==last-self.pos
            self.start=self.pos
        i=self.pos-self.start
        self.pos=end
        return self.buf[i:end-self.start]
r=Remote()
r.seek(SIZE-400000)
r.read()
z=zipfile.ZipFile(r)
print(len(z.filelist),sum(e.file_size for e in z.filelist if e.filename.startswith('system/')))
print([n for n in z.namelist() if n.endswith('.apk') and any(s in n.lower() for s in ['launcher','bang','onestep','idea','capsule'])])
for n in ['system/build.prop','META-INF/com/android/metadata','META-INF/com/google/android/updater-script']:
    if n in z.namelist():
        data=z.read(n)
        open(n.split('/')[-1],'wb').write(data)
        print(n,[x for x in data.decode(errors='replace').splitlines() if x.startswith(('ro.build.version','ro.build.fingerprint','ro.product.device','post-build','pre-device','ro.smartisan.version'))][:12])
