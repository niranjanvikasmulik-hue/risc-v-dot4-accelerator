    .ifndef MATRIX_K
    .error "Define MATRIX_K when assembling this program"
    .endif
    .if MATRIX_K < 1 || MATRIX_K > 64
    .error "MATRIX_K must fit the 256-byte A and B regions"
    .endif

    .equ FULL_GROUPS, MATRIX_K / 4
    .equ TAIL_LANES, MATRIX_K % 4
    .equ VECTOR_BYTES, 4 * ((MATRIX_K + 3) / 4)

    .macro accumulate_byte offset
    lb t4, \offset(t0)
    lb t5, \offset(t1)
    mul t6, t4, t5
    add t2, t2, t6
    .endm

    .section .text
    .globl _start
_start:
    lui s0, 0x10000           # RAM base and marker anchor
    mv s1, s0                 # Current packed A row
    addi s2, s0, 0x200        # Next C word
    li s3, 4                  # Rows remaining
    sw zero, 0x400(s0)
.Lrow:
    addi s4, s0, 0x100        # Restart at packed B column zero
    li s5, 4                  # Columns remaining
.Lcolumn:
    mv t0, s1                 # A cursor for this output
    mv t1, s4                 # B cursor for this output
    li t2, 0                  # Signed 32-bit accumulator

    .if FULL_GROUPS > 0
    li t3, FULL_GROUPS
.Lgroup:
    accumulate_byte 0
    accumulate_byte 1
    accumulate_byte 2
    accumulate_byte 3
    addi t0, t0, 4
    addi t1, t1, 4
    addi t3, t3, -1
    bnez t3, .Lgroup
    .endif

    .irp offset, 0, 1, 2
    .if \offset < TAIL_LANES
    accumulate_byte \offset
    .endif
    .endr

    sw t2, 0(s2)
    addi s2, s2, 4
    addi s4, s4, VECTOR_BYTES
    addi s5, s5, -1
    bnez s5, .Lcolumn
    addi s1, s1, VECTOR_BYTES
    addi s3, s3, -1
    bnez s3, .Lrow
    sw zero, 0x404(s0)
.Ldone:
    j .Ldone
