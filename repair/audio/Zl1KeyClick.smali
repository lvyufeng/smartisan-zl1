.class final Lcom/android/server/policy/Zl1KeyClick;
.super Ljava/lang/Object;
.implements Ljava/lang/Runnable;

.field private final context:Landroid/content/Context;

.method private constructor <init>(Landroid/content/Context;)V
    .registers 2
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V
    iput-object p1, p0, Lcom/android/server/policy/Zl1KeyClick;->context:Landroid/content/Context;
    return-void
.end method

.method static post(Lcom/android/server/policy/PhoneWindowManager;I)V
    .registers 5
    const/4 v0, 0x3
    if-eq p1, v0, :post
    const/4 v0, 0x4
    if-eq p1, v0, :post
    const/16 v0, 0x52
    if-eq p1, v0, :post
    const/16 v0, 0xbb
    if-ne p1, v0, :end
    :post
    iget-object v0, p0, Lcom/android/server/policy/PhoneWindowManager;->mHandler:Landroid/os/Handler;
    if-eqz v0, :end
    iget-object v1, p0, Lcom/android/server/policy/PhoneWindowManager;->mContext:Landroid/content/Context;
    if-eqz v1, :end
    new-instance v2, Lcom/android/server/policy/Zl1KeyClick;
    invoke-direct {v2, v1}, Lcom/android/server/policy/Zl1KeyClick;-><init>(Landroid/content/Context;)V
    invoke-virtual {v0, v2}, Landroid/os/Handler;->post(Ljava/lang/Runnable;)Z
    :end
    return-void
.end method

.method public run()V
    .registers 4
    :start
    iget-object v0, p0, Lcom/android/server/policy/Zl1KeyClick;->context:Landroid/content/Context;
    const-string v1, "audio"
    invoke-virtual {v0, v1}, Landroid/content/Context;->getSystemService(Ljava/lang/String;)Ljava/lang/Object;
    move-result-object v0
    check-cast v0, Landroid/media/AudioManager;
    if-eqz v0, :done
    invoke-virtual {v0}, Landroid/media/AudioManager;->getRingerMode()I
    move-result v1
    const/4 v2, 0x2
    if-ne v1, v2, :done
    const/4 v1, 0x0
    invoke-virtual {v0, v1}, Landroid/media/AudioManager;->playSoundEffect(I)V
    :stop
    .catch Ljava/lang/RuntimeException; {:start .. :stop} :fail
    :done
    return-void
    :fail
    move-exception v0
    return-void
.end method
