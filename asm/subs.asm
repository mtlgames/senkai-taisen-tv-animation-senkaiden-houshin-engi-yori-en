; Movie subtitles, drawn at run time above and below the picture (docs/re/graphics.md).
; Included by vwf.asm: it uses its font and widths. tools/subs.py writes the cues (work/gen/subs.bin).
;
; The movie loop (0x800653AC) is blocking and double buffered, 24 bits a pixel, a 320x240 screen whose picture is
; 320x176 (y 32, black bands) or 256x192 (y 24, a patterned frame with a title banner below). So a band is drawn only
; when its cue changes, once in each buffer, just before that buffer is shown. A band is first put back (black, or the
; pattern above the picture in the place of the banner) and the text is then drawn over it, outlined.
;
; It lives over the glyphs of rare kanji (no Japanese is drawn any more), below the string pool (0x800BEB08).

MOVIE_TABLE equ 0x800c40a4
CLEAR_IMAGE equ 0x8007d9a4
LOAD_IMAGE  equ 0x8007dacc
STORE_IMAGE equ 0x8007db2c
MOVE_IMAGE  equ 0x8007db8c
DRAW_SYNC   equ 0x8007d820
SET_MASK    equ 0x8007d788
PUT_DISPENV equ 0x8007e050
ROWS        equ 24          ; a band: two lines of 12
ROW_BYTES   equ 960         ; 320 pixels of 3 bytes

; the frame number of the sector just read: the load delay slot held a nop
.org 0x80065cdc
    j       subs_frame
    lw      v0, 8(a1)
.org 0x80065518             ; SetDispMask(0), when a movie starts
    jal     subs_reset
.org 0x800656f4             ; PutDispEnv(a0), once a frame; s1 = the movie's table row
    jal     subs_show
.org 0x8003ecc4             ; the sprintf of a save list row
    jal     save_row

.org 0x800ba000
.area 0x800beb08 - 0x800ba000

subs_frame:
    lui     at, hi(frame)
    sw      v0, lo(frame)(at)
    j       0x80065ce4
    nop

subs_reset:
    li      t0, drawn           ; no cue is at -1: every band is put back on the first frame
    li      t1, -1
    sw      t1, 0(t0)
    sw      t1, 4(t0)
    sw      t1, 8(t0)
    sw      t1, 12(t0)
    li      t0, frame
    j       SET_MASK
    sw      zero, 0(t0)

; s0 = the DISPENV, s1 = the table row, s2 = this buffer's drawn cues, s3 = the cue above, s4 = the cue below
subs_show:
    addiu   sp, sp, -0x30
    sw      ra, 0x2c(sp)
    sw      s4, 0x28(sp)
    sw      s3, 0x24(sp)
    sw      s2, 0x20(sp)
    sw      s1, 0x1c(sp)
    sw      s0, 0x18(sp)
    move    s0, a0

    li      t0, MOVIE_TABLE
    subu    t0, s1, t0
    srl     t0, t0, 5           ; the movie's number
    sltiu   v0, t0, 52
    beqz    v0, @@done
    sll     t0, t0, 1
    li      t1, cues
    addu    t0, t0, t1
    lhu     t0, 0(t0)
    li      t2, frame
    lw      t2, 0(t2)
    move    s3, zero
    addu    t0, t0, t1          ; t0 = the movie's first cue
    lhu     t3, 0(t0)
    li      v0, 0xffff
    beq     t3, v0, @@done      ; no words in this movie: the screen stays as it is
    move    s4, zero
@@cue:
    lhu     t3, 0(t0)           ; first frame
    lhu     t4, 2(t0)           ; frame after the last
    li      v0, 0xffff
    beq     t3, v0, @@found
    sltu    v0, t2, t3
    bnez    v0, @@next
    sltu    v0, t2, t4
    beqz    v0, @@next
    lbu     t5, 4(t0)           ; band
    nop
    bnez    t5, @@bottom
    nop
    b       @@next
    move    s3, t0              ; a card
@@bottom:
    move    s4, t0
@@next:
    lbu     t5, 5(t0)           ; lines
    addiu   t0, t0, 6
@@skip_line:
    lbu     v0, 0(t0)
    addiu   t0, t0, 1
    bnez    v0, @@skip_line
    nop
    addiu   t5, t5, -1
    bnez    t5, @@skip_line
    nop
    addiu   t0, t0, 1
    srl     t0, t0, 1
    b       @@cue
    sll     t0, t0, 1
@@found:
    lhu     t0, 2(s0)           ; disp.y: 0 or 240, the two buffers
    li      s2, drawn
    beqz    t0, @@upper
    nop
    addiu   s2, s2, 8
@@upper:
    lw      v0, 0(s2)
    nop
    beq     v0, s3, @@lower
    move    a0, zero
    sw      s3, 0(s2)
    jal     draw_band
    move    a1, s3
@@lower:
    lw      v0, 4(s2)
    nop
    beq     v0, s4, @@done
    li      a0, 1
    sw      s4, 4(s2)
    jal     draw_band
    move    a1, s4
@@done:
    move    a0, s0
    lw      ra, 0x2c(sp)
    lw      s4, 0x28(sp)
    lw      s3, 0x24(sp)
    lw      s2, 0x20(sp)
    lw      s1, 0x1c(sp)
    lw      s0, 0x18(sp)
    j       PUT_DISPENV
    addiu   sp, sp, 0x30

; a0 = x (halfwords), a1 = y, a2 = height: rect = a full row of the buffer shown; returns a0 = rect
set_rect:
    lui     at, hi(rect)
    addiu   at, at, lo(rect)
    sh      a0, 0(at)
    sh      a1, 2(at)
    li      t0, ROW_BYTES / 2
    sh      t0, 4(at)
    sh      a2, 6(at)
    jr      ra
    move    a0, at

; a0 = band (0 above, 1 below), a1 = its cue or 0 (blank). s0, s1 as above; s5 = y of the band in VRAM, s6 = row,
; s7 = the cue
draw_band:
    addiu   sp, sp, -0x30
    sw      ra, 0x2c(sp)
    sw      s7, 0x28(sp)
    sw      s6, 0x24(sp)
    sw      s5, 0x20(sp)
    sw      s4, 0x1c(sp)
    sw      s3, 0x18(sp)
    move    s7, a1
    move    s3, a0
    lw      s4, 0x14(s1)        ; the picture's y: 32 or 24
    nop
    addiu   s5, s4, -24
    srl     s5, s5, 1           ; above: 4 or 0
    beqz    s3, @@placed
    li      t1, 240
    subu    t1, t1, s4
    addu    s5, s5, t1          ; below: 212 or 216
@@placed:
    lhu     t0, 2(s0)           ; disp.y
    nop
    addu    s5, s5, t0

    li      v0, 24
    bne     s4, v0, @@black
    nop
    beqz    s3, @@out           ; the frame: nothing is burned into those movies, the band above keeps its pattern
    nop
    lhu     a0, 0(s0)           ; copy that pattern over the banner
    lhu     a1, 2(s0)
    jal     set_rect
    li      a2, ROWS
    lhu     a1, 0(s0)
    jal     MOVE_IMAGE
    move    a2, s5
    jal     DRAW_SYNC           ; the banner's tips reach the margins beside the picture: eight rows of each
    move    a0, zero
    li      s6, 0               ; 0, then 432 halfwords: the right margin
@@margin:
    lhu     a0, 0(s0)
    lhu     a1, 2(s0)
    addu    a0, a0, s6
    addiu   a1, a1, 184
    jal     set_rect
    li      a2, 8
    li      t0, 48
    sh      t0, 4(a0)
    lhu     a1, 0(s0)
    lhu     a2, 2(s0)
    addu    a1, a1, s6
    jal     MOVE_IMAGE
    addiu   a2, a2, 208
    jal     DRAW_SYNC
    move    a0, zero
    addiu   s6, s6, 432
    slti    v0, s6, 433
    bnez    v0, @@margin
    nop
    b       @@back
    nop
@@black:
    lhu     a0, 0(s0)
    move    a1, s5
    jal     set_rect
    li      a2, ROWS
    move    a1, zero
    move    a2, zero
    jal     CLEAR_IMAGE
    move    a3, zero
@@back:
    jal     DRAW_SYNC
    move    a0, zero
    beqz    s7, @@out
    move    s6, zero
@@row:
    lhu     a0, 0(s0)
    addu    a1, s5, s6
    jal     set_rect
    li      a2, 1
    li      a1, rowbuf
    jal     STORE_IMAGE
    nop
    jal     DRAW_SYNC
    move    a0, zero
    jal     text_row
    li      a0, 0               ; the outline of both lines, then their letters
    jal     text_row
    li      a0, 1
    lhu     a0, 0(s0)
    addu    a1, s5, s6
    jal     set_rect
    li      a2, 1
    li      a1, rowbuf
    jal     LOAD_IMAGE
    nop
    jal     DRAW_SYNC
    move    a0, zero
    addiu   s6, s6, 1
    slti    v0, s6, ROWS
    bnez    v0, @@row
    nop
@@out:
    lw      ra, 0x2c(sp)
    lw      s7, 0x28(sp)
    lw      s6, 0x24(sp)
    lw      s5, 0x20(sp)
    lw      s4, 0x1c(sp)
    lw      s3, 0x18(sp)
    jr      ra
    addiu   sp, sp, 0x30

; a0 = 0 outline, 1 letters: put row s6 of the cue s7 into rowbuf. s0 = the line, s1 = its top row, s2 = lines left,
; s3 = which pass, s4 = dy, s5 = dx
text_row:
    addiu   sp, sp, -0x30
    sw      ra, 0x2c(sp)
    sw      s0, 0x28(sp)
    sw      s1, 0x24(sp)
    sw      s2, 0x20(sp)
    sw      s3, 0x1c(sp)
    sw      s4, 0x18(sp)
    sw      s5, 0x14(sp)
    move    s3, a0
    lbu     s2, 5(s7)           ; lines
    addiu   s0, s7, 6
    li      v0, 1
    bne     s2, v0, @@line
    li      s1, 0
    li      s1, 6               ; one line: in the middle
@@line:
    li      s4, -1
@@dy:
    li      s5, -1
@@dx:
    bnez    s3, @@letters
    nop
    subu    a1, s6, s1
    addu    a1, a1, s4          ; the glyph row
    move    a2, s5
    b       @@draw
    li      a3, 0
@@letters:
    bnez    s4, @@skip          ; letters: once, at dy = 0, dx = 0
    nop
    bnez    s5, @@skip
    nop
    subu    a1, s6, s1
    move    a2, zero
    li      a3, 1
@@draw:
    sltiu   v0, a1, 12
    beqz    v0, @@skip
    nop
    jal     draw_row
    move    a0, s0
@@skip:
    addiu   s5, s5, 1
    slti    v0, s5, 2
    bnez    v0, @@dx
    nop
    addiu   s4, s4, 1
    slti    v0, s4, 2
    bnez    v0, @@dy
    nop
@@seek:
    lbu     v0, 0(s0)
    addiu   s0, s0, 1
    bnez    v0, @@seek
    nop
    addiu   s2, s2, -1
    bnez    s2, @@line
    addiu   s1, s1, 12
    lw      ra, 0x2c(sp)
    lw      s0, 0x28(sp)
    lw      s1, 0x24(sp)
    lw      s2, 0x20(sp)
    lw      s3, 0x1c(sp)
    lw      s4, 0x18(sp)
    lw      s5, 0x14(sp)
    jr      ra
    addiu   sp, sp, 0x30

; a0 = a line, a1 = the row of its glyphs (0..11), a2 = pixels to the side, a3 = 0 black, 1 the text's colour (white
; for voices, pale yellow for what the picture says): draw it centred into rowbuf. s7 = the cue
draw_row:
    move    t0, a0              ; measure
    li      t1, 0               ; t1 = width
    li      t9, widths
@@measure:
    lbu     t2, 0(t0)
    addiu   t0, t0, 1
    beqz    t2, @@measured
    addiu   t3, t2, -0x20
    sltiu   v0, t2, 0x80
    beqz    v0, @@measure
    addiu   t1, t1, 9           ; a symbol
    addiu   t1, t1, -9
    addu    t3, t3, t9
    lbu     t4, 0(t3)
    nop
    b       @@measure
    addu    t1, t1, t4
@@measured:
    li      t2, 320
    subu    t2, t2, t1
    srl     t2, t2, 1
    addu    t2, t2, a2          ; t2 = x
    move    t7, zero
    move    t8, zero
    beqz    a3, @@char
    move    t6, zero
    li      t7, 0xff
    li      t8, 0xff
    lbu     v0, 4(s7)
    li      t6, 0xff
    bnez    v0, @@char
    nop
    li      t8, 0xe8
    li      t6, 0x98
@@char:
    lbu     t3, 0(a0)
    addiu   a0, a0, 1
    beqz    t3, @@out
    sltiu   v0, t3, 0x80
    bnez    v0, @@letter
    addiu   t4, t3, -0x80
    sll     v0, t4, 3           ; symbol t4: 12 rows
    sll     t4, t4, 2
    addu    t4, t4, v0
    li      v0, symbols
    addu    t4, t4, v0
    addu    t4, t4, a1
    lbu     t5, 0(t4)           ; t5 = the row's pixels
    b       @@pixels
    li      t4, 9               ; t4 = advance
@@letter:
    addiu   t3, t3, -0x20
    addu    t4, t3, t9
    lbu     t4, 0(t4)
    sll     v0, t3, 3
    sll     t3, t3, 2
    addu    t3, t3, v0          ; * 12
    li      v0, font
    addu    t3, t3, v0
    addu    t3, t3, a1
    lbu     t5, 0(t3)
    nop
@@pixels:
    sll     v0, t2, 1
    addu    v0, v0, t2          ; x * 3
    li      t3, rowbuf
    addu    t3, t3, v0
@@pixel:
    beqz    t5, @@advance
    andi    v0, t5, 0x80
    beqz    v0, @@unset
    sll     t5, t5, 1
    sb      t7, 0(t3)
    sb      t8, 1(t3)
    sb      t6, 2(t3)
@@unset:
    andi    t5, t5, 0xff
    b       @@pixel
    addiu   t3, t3, 3
@@advance:
    b       @@char
    addu    t2, t2, t4
@@out:
    jr      ra
    nop

frame:      .word 0
drawn:      .word 0, 0, 0, 0    ; per buffer: the cue above, the cue below
rect:       .halfword 0, 0, 0, 0
symbols:    ; heart, star: 8x12
    .byte 0x00, 0x00, 0x6c, 0xfe, 0xfe, 0xfe, 0x7c, 0x38, 0x10, 0x00, 0x00, 0x00
    .byte 0x00, 0x10, 0x10, 0x38, 0xfe, 0x7c, 0x38, 0x6c, 0x44, 0x00, 0x00, 0x00
.align 2
rowbuf:     .fill ROW_BYTES, 0
.align 2
cues:       .incbin "work/gen/subs.bin"

.align 4
.include "asm/savelist.asm"
.include "asm/nameentry.asm"
.include "asm/miniyz.asm"
.include "asm/signs.asm"
.endarea
