; The panel game's rules in the proportional font (docs/re/text.md). The overlay's renderer (MINIYZ 0x80149FB0) draws
; one 12 px cell per pair of bytes; tools/insert.py points its first instructions here. Included by subs.asm.
;
; a0 = the string (ASCII, 0D new line, "\1" red, "\0" white), a1 = column (12 px), a2 = row (16 px), as before.

YZ_PLACE    equ 0x80149dec      ; a0 = column, a1 = row: clamps and stores them
YZ_COLOUR   equ 0x8013a4f4      ; a0 = colour
YZ_TAIL     equ 0x8013a9b4      ; the draw routine past its glyph lookup: v0 = glyph, s0 = x, s1 = y, frame 0xa8
YZ_LEFT     equ 0x80155a5c      ; the column lines start at
YZ_ROW      equ 0x80155a58
YZ_MERGE    equ 0x8014ba42      ; 1: keep what is under the glyph
YZ_SHADOW   equ 0x8014ba44      ; 1: draw a shadow first
YZ_CURRENT  equ 0x8014ba46      ; the colour in use
YZ_SHADOWS  equ 0x8014b72c      ; u16 per colour: its shadow

; s0 = the string, s1 = x in pixels, s2 = y, s3 = the line's left edge, s4 = the character's width, s5 = the colour
.org 0x800be000
miniyz_text:
    addiu   sp, sp, -0x30
    sw      ra, 0x2c(sp)
    sw      s5, 0x24(sp)
    sw      s4, 0x20(sp)
    sw      s3, 0x1c(sp)
    sw      s2, 0x18(sp)
    sw      s1, 0x14(sp)
    sw      s0, 0x10(sp)
    move    s0, a0
    andi    a0, a1, 0xffff
    jal     YZ_PLACE
    andi    a1, a2, 0xffff
    li      t0, YZ_LEFT
    lw      t0, 0(t0)
    li      t1, YZ_ROW
    lw      s2, 0(t1)
    sll     s3, t0, 1
    addu    s3, s3, t0
    sll     s3, s3, 2
    addiu   s3, s3, 2           ; column * 12 + 2
    move    s1, s3
    sll     s2, s2, 4
@@char:
    lbu     t0, 0(s0)
    addiu   s0, s0, 1
    beqz    t0, @@done
    li      v0, 0x0d
    bne     t0, v0, @@code
    li      v0, 0x5c            ; backslash
    move    s1, s3
    b       @@char
    addiu   s2, s2, 16
@@code:
    bne     t0, v0, @@letter
    addiu   t1, t0, -0x20
    lbu     t0, 0(s0)
    addiu   s0, s0, 1
    li      v0, 0x31            ; "1"
    beq     t0, v0, @@colour
    li      a0, 4
    li      a0, 1
@@colour:
    jal     YZ_COLOUR
    nop
    b       @@char
    nop
@@letter:
    li      t0, widths
    addu    t0, t0, t1
    lbu     s4, 0(t0)
    sll     t2, t1, 3
    sll     t1, t1, 2
    addu    t1, t1, t2          ; * 12
    li      t0, font
    addu    t0, t0, t1
    li      t2, yz_glyph        ; 12 rows of 12 pixels: our byte and an empty one
    li      t3, 12
@@row:
    lbu     t4, 0(t0)
    addiu   t0, t0, 1
    sh      t4, 0(t2)
    addiu   t3, t3, -1
    bnez    t3, @@row
    addiu   t2, t2, 2

    li      t0, YZ_SHADOW
    lhu     t0, 0(t0)
    nop
    beqz    t0, @@plain
    nop
    li      t0, YZ_CURRENT
    lhu     s5, 0(t0)
    li      t1, YZ_MERGE
    sh      zero, 0(t1)
    sll     t0, s5, 1
    li      t1, YZ_SHADOWS
    addu    t0, t0, t1
    lhu     a0, 0(t0)
    nop
    jal     YZ_COLOUR
    nop
    addiu   a0, s1, 1
    jal     put_glyph
    addiu   a1, s2, 1
    jal     YZ_COLOUR
    move    a0, s5
    li      t1, YZ_MERGE
    li      t0, 1
    sh      t0, 0(t1)
@@plain:
    move    a0, s1
    jal     put_glyph
    move    a1, s2
    li      t1, YZ_MERGE
    sh      zero, 0(t1)
    b       @@char
    addu    s1, s1, s4
@@done:
    lw      ra, 0x2c(sp)
    lw      s5, 0x24(sp)
    lw      s4, 0x20(sp)
    lw      s3, 0x1c(sp)
    lw      s2, 0x18(sp)
    lw      s1, 0x14(sp)
    lw      s0, 0x10(sp)
    jr      ra
    addiu   sp, sp, 0x30

; a0 = x, a1 = y: yz_glyph, through the overlay's draw routine (which returns for us)
put_glyph:
    addiu   sp, sp, -0xa8
    sw      s0, 0x98(sp)
    sw      ra, 0xa0(sp)
    sw      s1, 0x9c(sp)
    move    s0, a0
    move    s1, a1
    li      v0, yz_glyph
    j       YZ_TAIL
    nop

.align 4
yz_glyph:   .fill 24, 0
