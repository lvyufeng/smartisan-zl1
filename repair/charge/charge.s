// KeyguardQuickCharge.capturePredictPowerProperty, ARM64 M1 6.1.3.
// Offset zero corresponds to oatdata+0x466be4. Only the indicated
// ranges are installed. Preserve all ART call sites used outside debug UI.
.text
    b check_level
calculate_args:                     // original mov x2,x20 and calculator call
.org 0x24
adjust:                             // original load capacity and adjust animation
.org 0x30
    mov w21, w2                     // save capacity across adjust, not debug time
.org 0x50
    b schedule
check_level:
    ldr w0, [x20, #12]              // PowerProperty.capacityNow
    subs w0, w0, #100
    b.eq adjust                     // full: step time zero, still finalize the image
    mov x1, x19
    b calculate_args
schedule:
    ldrb w0, [x19, #127]            // original mNeedPredictPowerProperty
    cbz w0, done
    mov x1, x19
    mov w2, #0
    cmp w21, #100
    mov w3, #5000
    mov w4, #60000
    csel w3, w4, w3, eq
    nop
.org 0x8c
predict:                            // original predictBatteryProperty(false, delay)
.org 0xa8
done:                               // original epilogue
