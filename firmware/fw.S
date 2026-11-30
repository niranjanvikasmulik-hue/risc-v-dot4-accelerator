    .section .text
    .globl _start
_start:
    li t0, 0x80808080
    li t1, 0x80808080
    lui t3, 0x10000
    sw zero, 0x400(t3)
    .insn r 0x0b, 0, 15, t2, t0, t1
    sw t2, 0x200(t3)
    sw zero, 0x404(t3)
done:
    j done
