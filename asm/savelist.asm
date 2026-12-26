; The save list's rows in English (docs/re/text.md, "Save titles"). Included by subs.asm, inside its area; subs.asm
; also points the call here.
;
; The row is made by sprintf at 0x8003ECC4 from pieces of the card title, which the caller holds at sp+0x20. This
; stands in for that call: a0 = the row, a2 = the slot's number, the title's other fields are looked up in the tables
; tools/savelist.py writes. The title: chapter numeral at 14, place at 20 (12 bytes), time at 34 (10), hero at 46 (8).

SPRINTF     equ 0x80081534

; a0 = the title's bytes, a1 = a table of (key, value) rows ending in a zero word, a2 = key bytes, a3 = row bytes.
; v0 = the value of the matching row, or 0
find_row:
    lw     t0, 0(a1)
    move    t1, zero
    beqz    t0, @@none
    nop
@@byte:
    addu    t2, a0, t1
    addu    t3, a1, t1
    lbu     t2, 0(t2)
    lbu     t3, 0(t3)
    addiu   t1, t1, 1
    bne     t2, t3, @@next
    nop
    bne     t1, a2, @@byte
    nop
    jr      ra
    addu    v0, a1, a2
@@next:
    b       find_row
    addu    a1, a1, a3
@@none:
    jr      ra
    move    v0, zero

save_row:
    addiu   sp, sp, -0x50
    sw      ra, 0x4c(sp)
    sw      s0, 0x48(sp)
    sw      s1, 0x44(sp)
    sw      s2, 0x40(sp)
    sw      s3, 0x3c(sp)
    move    s2, a0
    move    s3, a2
    addiu   s0, sp, 0x70        ; the title: 0x20 into the caller's frame

    li      s1, numerals        ; the chapter
    li      t4, '1'
@@numeral:
    lhu     t0, 0(s1)
    lbu     t1, 14(s0)
    lbu     t2, 15(s0)
    beqz    t0, @@odd
    sll     t2, t2, 8
    or      t1, t1, t2
    beq     t0, t1, @@chapter
    addiu   s1, s1, 2
    b       @@numeral
    addiu   t4, t4, 1
@@odd:
    li      t4, '?'
@@chapter:
    sb      t4, 0x20(sp)
    sb      zero, 0x21(sp)

    addiu   t0, sp, 0x28        ; the time: ten bytes as they are
    li      t1, 10
    addiu   t2, s0, 34
@@time:
    lbu     t3, 0(t2)
    addiu   t2, t2, 1
    sb      t3, 0(t0)
    addiu   t1, t1, -1
    bnez    t1, @@time
    addiu   t0, t0, 1
    sb      zero, 0(t0)

    addiu   a0, s0, 46          ; the hero
    li      a1, save_heroes
    li      a2, 8
    jal     find_row
    li      a3, 16
    bnez    v0, @@hero
    nop
    li      v0, no_name
@@hero:
    sw      v0, 0x10(sp)
    addiu   a0, s0, 20          ; the place
    li      a1, save_places
    li      a2, 12
    jal     find_row
    li      a3, 28
    bnez    v0, @@place
    nop
    li      v0, no_name
@@place:
    sw      v0, 0x14(sp)
    addiu   t0, sp, 0x28
    sw      t0, 0x18(sp)
    move    a0, s2
    li      a1, row_format
    move    a2, s3
    jal     SPRINTF
    addiu   a3, sp, 0x20

    lw      ra, 0x4c(sp)
    lw      s0, 0x48(sp)
    lw      s1, 0x44(sp)
    lw      s2, 0x40(sp)
    lw      s3, 0x3c(sp)
    jr      ra
    addiu   sp, sp, 0x50

row_format: .asciiz "%s Ch.%s %s  %s  %s"
no_name:    .asciiz "---"
.align 2
numerals:   ; 1..7 in Shift-JIS, as the two bytes read as a little-endian halfword
    .halfword 0xea88, 0xf193, 0x4f8e, 0x6c8e, 0xdc8c, 0x5a98, 0xb58e, 0
.align 4
save_places: .incbin "work/gen/save_places.bin"
.align 4
save_heroes: .incbin "work/gen/save_heroes.bin"
