"""Emulate the patched ARM64 slice with ART calls stubbed out (Unicorn 2)."""
from pathlib import Path
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM
from unicorn.arm64_const import (UC_ARM64_REG_X19, UC_ARM64_REG_X20,
                                 UC_ARM64_REG_X1, UC_ARM64_REG_X2,
                                 UC_ARM64_REG_X3, UC_ARM64_REG_X0, UC_ARM64_REG_PC)

code = Path('charge.bin').read_bytes()
assert len(code) == 140
for capacity in range(101):
    for enabled in (0, 1):
        u = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
        u.mem_map(0x1000, 0x3000)
        u.mem_write(0x1000, code)
        u.reg_write(UC_ARM64_REG_X19, 0x2000)
        u.reg_write(UC_ARM64_REG_X20, 0x3000)
        u.mem_write(0x300c, capacity.to_bytes(4, 'little'))
        u.mem_write(0x207f, bytes([enabled]))
        read = u.reg_read
        if capacity < 100:
            u.emu_start(0x1000, 0x1008, count=20)
            assert read(UC_ARM64_REG_PC) == 0x1008
            assert read(UC_ARM64_REG_X1) == 0x2000 and read(UC_ARM64_REG_X2) == 0x3000
            u.reg_write(UC_ARM64_REG_X0, 1234)
            start = 0x1024
        else:
            start = 0x1000
        u.emu_start(start, 0x1034, count=20)
        assert read(UC_ARM64_REG_PC) == 0x1034
        assert read(UC_ARM64_REG_X2) == capacity
        assert read(UC_ARM64_REG_X3) == (0 if capacity == 100 else 1234)
        for reg in (UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2, UC_ARM64_REG_X3):
            u.reg_write(reg, 0xdead)
        u.emu_start(0x1050, 0x108c if enabled else 0x10a8, count=20)
        assert read(UC_ARM64_REG_PC) == (0x108c if enabled else 0x10a8)
        if enabled:
            assert read(UC_ARM64_REG_X1) == 0x2000 and read(UC_ARM64_REG_X2) == 0
            assert read(UC_ARM64_REG_X3) == (60000 if capacity == 100 else 5000)
        else:
            assert read(UC_ARM64_REG_X1) == 0xdead
print('202 cases passed')
