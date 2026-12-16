"""Restore Smartisan's native charge-only row and route the USB notification
to the stock chooser with or without debugging. Only M1 6.1.3 LP64.
No changes to MANAGE_USB enforcement, file-transfer restrictions or adbd.
"""
from pathlib import Path
import hashlib,struct
root=Path("repair/usb")
def adapt(src,expected,pc,target,dest):
    original=Path(src).read_bytes()
    if hashlib.sha256(original).hexdigest()!=expected:
        raise ValueError(src)
    # ART oatdump reports addresses relative to oatdata, at file offset 4096.
    assert original[4096:4100]==b'oat\n'
    position=4096+pc
    delta=(target-pc)//4
    assert 0<delta<0x40000 and pc+delta*4==target
    # Both sites select a presentation branch via CBNZ W0.
    assert struct.unpack_from('<I',original,position)[0]==(0x35000000|(delta<<5))
    code=struct.pack('<I',0x14000000|delta)
    result=original[:position]+code+original[position+4:]
    (root/(dest+'.bin')).write_bytes(code)
    (root/(dest+'.odex')).write_bytes(result)
    print(dest,position,len(original)-position-4,hashlib.sha256(result).hexdigest())
adapt("work/m1/system/priv-app/SettingsSmartisan/oat/arm64/SettingsSmartisan.odex",
      "af0e70a830862971c94e53d4a5574be0534371311997a2efff8df82dda6e6d95",
      0x990628,0x990630,"settings")
adapt("repair/display/services.odex",
      "1a5e1025ee569422991075e3b2f24dea3b97ed6320de973b1ffce4f0d8ee0e7e",
      0x137f4e4,0x137f640,"services")
