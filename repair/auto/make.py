"""Build a classpath overlay from the operator's M1 6.1.3 services.odex."""
from pathlib import Path

root=Path('src/com/android/server/power')
out=Path('classes/com/android/server/power')
out.mkdir(parents=True,exist_ok=True)
files=list(root.glob('AutoBrightnessController*.smali'))
assert len(files)==12
A='Lcom/android/server/power/AutoBrightnessController'
T=A+'$SensorHandleTask;'
D=A+'$SensorData;'
W='Lcom/android/server/power/LuxWindow;'
A+=';'
def method(s,signature,body):
    i=s.index(signature)
    i=s.index('\n',i)
    j=s.index('.end method',i)
    return s[:i]+'\n'+body+'\n'+s[j:]
for p in files:
    s=p.read_text()
    # Keep the previous five-step preferences intact for rollback.
    s=s.replace('"auto_brightness_lux"','"zl1_auto_lux_v1"').replace('"auto_brightness_backlight"','"zl1_auto_values_v1"')
    if p.stem=='AutoBrightnessController':
        s=method(s,'.method private initExtendArray()V','    .registers 2\n'+''.join(
            f'    invoke-static {{}}, {W}->{getter}(){typ}\n    move-result-object v0\n    iput-object v0, p0, {A}->{field}:{typ}\n'
            for getter,field,typ in [('levels','mOriginLuxs','[I'),('values','mOriginValues','[I'),('lows','lows','[I'),('highs','highs','[I'),('bands','mExtendLuxs','[[I')])+'    return-void')
        # Preserve the read-only dump fix; no recalculation on an empty queue.
        i=s.index('    invoke-virtual {v3}, '+A[:-1]+'$LuxStabilizer;->getStabilizedLux()I')
        j=s.index('    int-to-float v2, v3',i)
        s=s[:i]+f'''    if-eqz v3, :cond_90
    iget v4, v3, {A[:-1]}$LuxStabilizer;->mStabilizedLuxUpdateTime:I
    if-eqz v4, :cond_90
    iget v3, v3, {A[:-1]}$LuxStabilizer;->mStabilizedLux:I
''' +s[j:]
    if p.stem=='AutoBrightnessController$LuxStabilizer':
        s=s.replace('.field private mStabilizedLux:', '.field mStabilizedLux:').replace('.field private mStabilizedLuxUpdateTime:', '.field mStabilizedLuxUpdateTime:')
    if p.stem=='AutoBrightnessController$SensorHandleTask':
        s=s.replace('# instance fields',f'# instance fields\n.field private window:{W}')
        i=s.index('    return-void')
        s=s[:i]+f'''    new-instance v0, {W}
    invoke-direct {{v0}}, {W}-><init>()V
    iput-object v0, p0, {T}->window:{W}
''' +s[i:]
        s=method(s,'.method private clearData()V',f'''    .registers 2
    iget-object v0, p0, {T}->window:{W}
    invoke-virtual {{v0}}, {W}->clear()V
    return-void''')
        s=method(s,'.method private handleData(',f'''    .registers 8
    iget-object v5, p0, {T}->this$0:{A}
    invoke-static {{v5}}, {A}->access$1300({A})I
    move-result v2
    if-gez v2, :known
    invoke-direct {{p0}}, {T}->getCurrentBrightness()I
    move-result v2
    invoke-static {{v5, v2}}, {A}->access$1302({A}I)I
    :known
    iget-object v0, p0, {T}->window:{W}
    invoke-virtual {{p1}}, {D}->getLux()I
    move-result v1
    invoke-static {{v5}}, {A}->access$300({A})[I
    move-result-object v3
    invoke-static {{v5}}, {A}->access$500({A})[I
    move-result-object v4
    invoke-virtual {{v0, v1, v2, v3, v4}}, {W}->accept(II[I[I)I
    move-result v1
    if-ltz v1, :done
    invoke-virtual {{p1}}, {D}->getTime()I
    move-result v2
    invoke-direct {{p0, v2, v1}}, {T}->switchToNextLevel(II)V
    :done
    return-void''')
    (out/p.name).write_text(s)
