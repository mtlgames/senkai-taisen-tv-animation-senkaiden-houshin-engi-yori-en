; Proportional Latin text for the canvas renderer (docs/re/font.md). Assembled over SLPS_027.36 by tools/build.py:
;   armips asm/vwf.asm -erroronwarning -root <repo>      (tools/font.py writes the two binaries to work/gen first)
;
; ASCII 0x20..0x7E is one byte per character, drawn with its own width; Shift-JIS pairs keep the 12 px cell, so
; untranslated text looks as before. The pen is x = column * 12 + 0x560(gp) - 0x55C(gp). 0x55C(gp) was the kerning
; after a comma in units of 4 px and is a pixel count here: every routine that moves the cursor already clears it.
;
; Everything lives inside the routines it replaces (0x80034E50..0x80035CD4), no free space is used.
; The double-size mode 0xE20(gp) is dropped: only script opcode 13 sets it, and no script uses that.

.psx
.open "work/tree/SLPS_027.36", "work/gen/SLPS_027.36", 0x8000F800

COL       equ 0xe3c         ; gp: cursor column (12 px cells)
LEFT      equ 0xe38         ; gp: column a new line starts at
ROW       equ 0xe40         ; gp: cursor row (16 px)
KERN      equ 0x55c         ; gp: pixels to take off the pen
SHIFT     equ 0x560         ; gp: pixels to add (centred lines)
STYLE     equ 0xc54         ; gp: 0 plain, 1 outline, 2 drop shadow
COLOUR    equ 0xd68         ; gp: current colour
MSG_PAIRS equ 0x30          ; gp: battle messages: 2-byte characters drawn
MSG_BYTES equ 0x34          ; gp: battle messages: single bytes passed
CTX_PC    equ 0x304         ; script context: text pointer

LOOKUP    equ 0x80034614    ; a0 = 2-byte code -> v0 = glyph (12 rows of 2 bytes) or 0
BLIT      equ 0x80034ad8    ; a0 = 16x16 4bpp glyph, a1 = x, a2 = y: transparent
EXPAND    equ 0x80044710    ; a0 = buffer, a1 = glyph: 1bpp to 4bpp in the current colour
SETCOLOUR equ 0x800447d4    ; a0 = colour
SHADES    equ 0x800c4030    ; u16 per colour: its outline colour
CANVAS    equ 0x800e0b40
STRIDE    equ 138
WIDTH     equ 276

; ---------------------------------------------------------------- helpers, over the opaque blitter
.org 0x80034e50
.area 0x174

; a0 = x, a1 = y, a2 = width: clear a 16-row strip of the canvas
clear_strip:
    bltz    a0, @@out
    sll     v0, a1, 4
    addu    v0, v0, a1
    sll     v0, v0, 2
    addu    v0, v0, a1
    sll     v0, v0, 1              ; y * 138
    li      t0, CANVAS
    addu    t0, t0, v0
    li      t1, 16
@@row:
    move    t2, a0
    addu    t3, a0, a2
    slti    v0, t3, WIDTH + 1
    bnez    v0, @@pixel
    nop
    li      t3, WIDTH
@@pixel:
    srl     v0, t2, 1
    addu    v0, v0, t0
    lbu     v1, 0(v0)
    andi    t4, t2, 1
    beqz    t4, @@even
    andi    t5, v1, 0xf0           ; even x is the low nibble
    andi    t5, v1, 0x0f
@@even:
    sb      t5, 0(v0)
    addiu   t2, t2, 1
    slt     v0, t2, t3
    bnez    v0, @@pixel
    nop
    addiu   t1, t1, -1
    bnez    t1, @@row
    addiu   t0, t0, STRIDE
@@out:
    jr      ra
    nop

; a0 = x, a1 = y: draw the glyph char_info found, in the current colour. Skips a pass that starts off the canvas.
draw_at:
    bltz    a0, @@out
    nop
    bltz    a1, @@out
    nop
    addiu   sp, sp, -0xa0
    sw      ra, 0x98(sp)
    sw      a0, 0x90(sp)
    sw      a1, 0x94(sp)
    li      v0, glyph_ptr
    lw      a1, 0(v0)
    jal     EXPAND
    addiu   a0, sp, 0x10
    lw      a1, 0x90(sp)
    lw      a2, 0x94(sp)
    jal     BLIT
    addiu   a0, sp, 0x10
    lw      ra, 0x98(sp)
    nop
    jr      ra
    addiu   sp, sp, 0xa0
@@out:
    jr      ra
    nop

; after one battle-message character: count it in the counter the message loop reads its position from
msg_advance:
    li      v0, last_size
    lw      v0, 0(v0)
    li      v1, 2
    beq     v0, v1, @@pair
    nop
    lw      v0, MSG_BYTES(gp)
    nop
    addiu   v0, v0, 1
    jr      ra
    sw      v0, MSG_BYTES(gp)
@@pair:
    lw      v0, MSG_PAIRS(gp)
    nop
    addiu   v0, v0, 1
    jr      ra
    sw      v0, MSG_PAIRS(gp)
.endarea

; ---------------------------------------------------------------- the character renderer
.org 0x80034fc4
.area 0xb84

; a0 = the character's bytes. v0 = 0 drawn, 1 end of text (second byte 00), 2 new line (second byte 0D)
draw_char:
    addiu   sp, sp, -0x38
    sw      ra, 0x34(sp)
    sw      s7, 0x30(sp)
    sw      s6, 0x2c(sp)
    sw      s5, 0x28(sp)
    sw      s4, 0x24(sp)
    sw      s3, 0x20(sp)
    sw      s2, 0x1c(sp)
    sw      s1, 0x18(sp)
    sw      s0, 0x14(sp)
    move    s0, a0
    lbu     s1, 0(s0)
    lbu     s2, 1(s0)
    addiu   v0, s1, -0x20
    sltiu   s7, v0, 0x5f            ; s7 = 1: ASCII, the second byte is not part of it
    bnez    s7, @@measure
    nop
    bnez    s2, @@not_end
    li      v0, 0x0d
    sw      zero, KERN(gp)
    sw      zero, SHIFT(gp)
    b       @@return
    li      v0, 1
@@not_end:
    bne     s2, v0, @@measure
    nop
    jal     new_line
    sw      zero, SHIFT(gp)
    b       @@return
    li      v0, 2

@@measure:
    jal     char_info
    move    a0, s0
    move    s3, v1                  ; s3 = width
    beqz    s7, @@cell_limit
    nop
    jal     pen_x
    nop
    addu    v0, v0, s3
    slti    v0, v0, WIDTH + 2       ; the last pixel of a width is the gap to the next letter
    b       @@limit
    nop
@@cell_limit:
    lw      v0, COL(gp)
    nop
    slti    v0, v0, 23
@@limit:
    bnez    v0, @@place
    nop
    jal     new_line
    nop
@@place:
    jal     pen_x
    nop
    move    s4, v0                  ; s4 = x
    lw      s5, ROW(gp)
    nop
    sll     s5, s5, 4               ; s5 = y
    lhu     v1, STYLE(gp)
    li      v0, 1
    beq     v1, v0, @@outline
    li      v0, 2
    beq     v1, v0, @@shadow
    nop

    move    a0, s4                  ; plain: opaque
    move    a1, s5
    jal     clear_strip
    move    a2, s3
    b       @@final
    nop

@@outline:
    jal     shade
    li      s2, -1                  ; s2 = dy (the character's second byte is read again below)
@@outline_row:
    li      s6, -1                  ; s6 = dx
@@outline_pass:
    addu    a0, s4, s6
    jal     draw_at
    addu    a1, s5, s2
    addiu   s6, s6, 1
    slti    v0, s6, 2
    bnez    v0, @@outline_pass
    nop
    addiu   s2, s2, 1
    slti    v0, s2, 2
    bnez    v0, @@outline_row
    nop
    jal     unshade
    nop
    bnez    s7, @@final             ; full-width glyphs are drawn twice for weight; it would close up small letters
    nop
    move    a1, s5
    jal     draw_at
    addiu   a0, s4, 1
    b       @@final
    nop

@@shadow:
    jal     shade
    nop
    move    a1, s5
    jal     draw_at
    addiu   a0, s4, 1
    addiu   a1, s5, 1
    jal     draw_at
    addiu   a0, s4, 1
    jal     unshade
    nop

@@final:
    move    a0, s4
    jal     draw_at
    move    a1, s5

    lw      v1, COL(gp)
    lw      v0, KERN(gp)
    beqz    s7, @@advance_cell
    nop
    subu    v0, v0, s3
@@carry:
    slti    t0, v0, -11
    beqz    t0, @@store
    nop
    addiu   v0, v0, 12
    b       @@carry
    addiu   v1, v1, 1
@@advance_cell:
    addiu   v1, v1, 1
    li      t0, 0x81
    bne     s1, t0, @@store
    lbu     t1, 1(s0)
    li      t0, 0x41                ; the Japanese comma: the next character moves 4 px closer
    bne     t1, t0, @@store
    nop
    addiu   v0, v0, 4
@@store:
    sw      v1, COL(gp)
    sw      v0, KERN(gp)
    li      t0, last_size
    li      t1, 2
    subu    t1, t1, s7
    sw      t1, 0(t0)
    move    v0, zero
@@return:
    lw      ra, 0x34(sp)
    lw      s7, 0x30(sp)
    lw      s6, 0x2c(sp)
    lw      s5, 0x28(sp)
    lw      s4, 0x24(sp)
    lw      s3, 0x20(sp)
    lw      s2, 0x1c(sp)
    lw      s1, 0x18(sp)
    lw      s0, 0x14(sp)
    jr      ra
    addiu   sp, sp, 0x38

; v0 = pen x
pen_x:
    lw      v1, COL(gp)
    lw      t0, SHIFT(gp)
    sll     v0, v1, 1
    addu    v0, v0, v1
    sll     v0, v0, 2
    addu    v0, v0, t0
    lw      t0, KERN(gp)
    jr      ra
    subu    v0, v0, t0

new_line:
    lw      v0, ROW(gp)
    lw      v1, LEFT(gp)
    addiu   v0, v0, 1
    slti    t0, v0, 15
    bnez    t0, @@fits
    sw      v1, COL(gp)
    li      v0, 14
@@fits:
    sw      v0, ROW(gp)
    jr      ra
    sw      zero, KERN(gp)

; switch to the outline colour, and back
shade:
    lhu     v0, COLOUR(gp)
    li      t0, saved_colour
    sw      v0, 0(t0)
    li      t0, SHADES
    sll     v0, v0, 1
    addu    v0, v0, t0
    lhu     a0, 0(v0)
    j       SETCOLOUR
    nop
unshade:
    li      t0, saved_colour
    lw      a0, 0(t0)
    j       SETCOLOUR
    nop

; a0 = a character: glyph_ptr = its glyph, v1 = its width. Codes the font has not got draw as a question mark.
char_info:
    lbu     t0, 0(a0)
    li      v1, 12
    addiu   t0, t0, -0x20
    sltiu   v0, t0, 0x5f
    beqz    v0, @@cell
    nop
    li      t1, widths
    addu    t1, t1, t0
    lbu     v1, 0(t1)
    sll     v0, t0, 1
    addu    v0, v0, t0
    sll     v0, v0, 2               ; 12 bytes per glyph, one per row
    li      t1, font
    addu    t1, t1, v0
    li      t2, glyph_wide
    li      t3, 12
@@row:
    lbu     v0, 0(t1)
    addiu   t1, t1, 1
    addiu   t3, t3, -1
    sb      v0, 0(t2)
    bnez    t3, @@row
    addiu   t2, t2, 2
    li      v0, glyph_wide
    li      t0, glyph_ptr
    jr      ra
    sw      v0, 0(t0)
@@cell:
    addiu   sp, sp, -0x18
    sw      ra, 0x14(sp)
    bltz    t0, @@blank             ; a control byte draws a space, as before
    nop
    jal     LOOKUP
    nop
    bnez    v0, @@found
    nop
    li      a0, code_question
    b       @@fixed
    nop
@@blank:
    li      a0, code_space
@@fixed:
    jal     LOOKUP
    nop
@@found:
    li      t0, glyph_ptr
    sw      v0, 0(t0)
    lw      ra, 0x14(sp)
    li      v1, 12
    jr      ra
    addiu   sp, sp, 0x18

; a0 = string: draw up to its end or a new line. Replaces the loops that copied two bytes at a time.
; v0 = 1 end, 2 new line
draw_string:
    addiu   sp, sp, -0x20
    sw      ra, 0x1c(sp)
    sw      s0, 0x18(sp)
    move    s0, a0
@@next:
    lbu     v0, 0(s0)
    nop
    bnez    v0, @@draw
    move    a0, s0
    li      a0, code_end
@@draw:
    jal     draw_char
    nop
    bnez    v0, @@done
    nop
    li      t0, last_size
    lw      t0, 0(t0)
    nop
    b       @@next
    addu    s0, s0, t0
@@done:
    lw      ra, 0x1c(sp)
    lw      s0, 0x18(sp)
    jr      ra
    addiu   sp, sp, 0x20

; a0 = string, a1 = cells of the field, a2 = its first column: v0 = pixels that centre the string in the field.
; A string wider than the field sticks out on both sides, but never past the left edge of the canvas.
center_offset:
    move    t0, zero
@@next:
    lbu     t1, 0(a0)
    lbu     t2, 1(a0)
    addiu   t1, t1, -0x20
    bltz    t1, @@done
    sltiu   v0, t1, 0x5f
    beqz    v0, @@cell
    nop
    li      t3, widths
    addu    t3, t3, t1
    lbu     t3, 0(t3)
    addiu   a0, a0, 1
    b       @@next
    addu    t0, t0, t3
@@cell:
    beqz    t2, @@done
    addiu   a0, a0, 2
    b       @@next
    addiu   t0, t0, 12
@@done:
    sll     v0, a1, 1
    addu    v0, v0, a1
    sll     v0, v0, 2
    subu    v0, v0, t0
    sra     v0, v0, 1
    andi    a2, a2, 0xffff
    sll     v1, a2, 1
    addu    v1, v1, a2
    sll     v1, v1, 2
    subu    v1, zero, v1
    slt     t0, v0, v1
    beqz    t0, @@out
    nop
    move    v0, v1
@@out:
    jr      ra
    nop

; "9 turns left", "Final turn", "... is stunned": the game makes the banner 6 pixels a byte wide, in tiles of 8, and
; writes from its left edge. a0 = string: v0 = the bytes of a banner as wide as the drawn text.
banner_length:
    addiu   sp, sp, -0x18
    sw      ra, 0x10(sp)
    li      a1, 32
    jal     center_offset
    move    a2, zero
    sll     v0, v0, 1
    li      t0, 32 * 12 + 7
    subu    t0, t0, v0              ; the width + 7
    srl     t0, t0, 3
    sll     t0, t0, 3
    addiu   t0, t0, 5
    li      t1, 43691               ; / 6 is * 43691 >> 18
    multu   t0, t1
    lw      ra, 0x10(sp)
    mflo    v0
    addiu   sp, sp, 0x18
    jr      ra
    srl     v0, v0, 18

; The script text loop's call: a0 = character, s0 = script context. English has about twice the letters of the
; Japanese, so a tick types two of them when both are ASCII.
type_char:
    addiu   sp, sp, -0x20
    sw      ra, 0x1c(sp)
    sw      s1, 0x18(sp)
    jal     draw_char
    lbu     s1, 0(a0)
    bnez    v0, @@out
    addiu   t0, s1, -0x20
    sltiu   t0, t0, 0x5f
    beqz    t0, @@out
    lw      a0, CTX_PC(s0)
    nop
    lbu     t0, 0(a0)
    nop
    addiu   t0, t0, -0x20
    sltiu   t0, t0, 0x5f
    beqz    t0, @@out
    addiu   t0, a0, 1
    jal     draw_char
    sw      t0, CTX_PC(s0)
@@out:
    lw      ra, 0x1c(sp)
    lw      s1, 0x18(sp)
    jr      ra
    addiu   sp, sp, 0x20

; Code 1B 00: drawing it clears KERN and SHIFT. At the end of a name that code 1B 0A put into a line (0x56A = 1: the
; text was called), the line goes on, and the pen has to stay where it is.
text_end:
    lh      v0, 0x56a(s0)
    li      v1, 1
    beq     v0, v1, @@inserted
    nop
    j       draw_char
    nop
@@inserted:
    jr      ra
    nop

; The centred-line collector (0x80040498) dropped single bytes: s0 = the character, append it.
collect_ascii:
    lw      v0, 0x76c(gp)
    lw      v1, 0x768(gp)
    sb      s0, 0(v0)
    addiu   v0, v0, 1
    sw      v0, 0x76c(gp)
    addiu   v1, v1, 1
    j       0x80040690
    sw      v1, 0x768(gp)

    .align 4
glyph_ptr:      .word 0
saved_colour:   .word 0
last_size:      .word 2
glyph_wide:     .fill 24, 0
code_space:     .byte 0x81, 0x40
code_question:  .byte 0x81, 0x48
code_end:       .byte 0, 0, 0, 0
font:           .incbin "work/gen/font.bin"
widths:         .incbin "work/gen/widths.bin"
.endarea

; ---------------------------------------------------------------- strings at a pixel position (menus)
.org 0x80035b48
.area 0x18c
; a0 = string, a1 = x, a2 = y. Stops at the first control byte or at the right edge.
draw_string_at:
    addiu   sp, sp, -0x28
    sw      ra, 0x24(sp)
    sw      s3, 0x20(sp)
    sw      s2, 0x1c(sp)
    sw      s1, 0x18(sp)
    sw      s0, 0x14(sp)
    move    s0, a0
    li      v0, -4
    and     s1, a1, v0
    addiu   s1, s1, 6
    move    s2, a2
@@next:
    lbu     v0, 0(s0)
    nop
    sltiu   v0, v0, 0x20
    bnez    v0, @@done
    nop
    jal     char_info
    move    a0, s0
    move    s3, v1
    addu    v0, s1, s3
    slti    v0, v0, WIDTH + 2
    beqz    v0, @@done
    move    a0, s1
    move    a1, s2
    jal     clear_strip
    move    a2, s3
    move    a0, s1
    jal     draw_at
    move    a1, s2
    lbu     v0, 0(s0)
    addu    s1, s1, s3
    addiu   v0, v0, -0x20
    sltiu   v0, v0, 0x5f
    li      v1, 2
    subu    v1, v1, v0
    b       @@next
    addu    s0, s0, v1
@@done:
    lw      ra, 0x24(sp)
    lw      s3, 0x20(sp)
    lw      s2, 0x1c(sp)
    lw      s1, 0x18(sp)
    lw      s0, 0x14(sp)
    jr      ra
    addiu   sp, sp, 0x28
.endarea

; ---------------------------------------------------------------- callers
; Each loop took ten instructions: byte, byte, draw, branch back. The last one (a delay slot) stays.
.macro string_loop, address, string
    .org address
    jal     draw_string
    move    a0, string
    .fill 7 * 4, 0
.endmacro

    string_loop 0x80035da4, s0      ; numbers at the cursor
    string_loop 0x80035eb0, s0
    string_loop 0x800377e0, s0      ; choices
    string_loop 0x8003784c, s0
    string_loop 0x80037924, s0      ; choices, centred
    string_loop 0x80037a08, s0
    string_loop 0x80038080, s0
    string_loop 0x8003c854, s0
    string_loop 0x8003cbf8, s0      ; speaker name
    string_loop 0x80046ac4, s0      ; text at a cell
    string_loop 0x80046ba4, s0      ; centred text
    string_loop 0x8004e448, s0
    string_loop 0x800524d0, s0
    string_loop 0x80040740, s0      ; a collected centred line

; Centred text: the pair count and its float arithmetic become one call.
.org 0x800406a4
    lui     v0, 0x800d
    addiu   s0, v0, -0x430
    lh      a1, 0x570(s1)
    lw      s6, COL(gp)
    lw      s5, ROW(gp)
    addiu   a1, a1, 1
    move    a2, s6
    jal     center_offset
    move    a0, s0
    .fill 0x80040728 - ., 0
.org 0x800378a4
    sra     s2, v1, 0x10
    move    a0, s0
    li      a1, 5
    jal     center_offset
    move    a2, s2
    .fill 0x8003790c - ., 0
.org 0x80037988
    sra     s2, v1, 0x10
    move    a0, s0
    li      a1, 5
    jal     center_offset
    move    a2, s2
    .fill 0x800379f0 - ., 0
.org 0x80037ff8
    move    s0, s1
    move    a0, s1
    li      a1, 5
    jal     center_offset
    move    a2, s3
    .fill 0x80038068 - ., 0
.org 0x8003c7d0                     ; s0 is the script context up to here
    lh      s2, 0x31c(s0)
    li      a1, 0x18
    move    s0, s1
    move    a0, s1
    jal     center_offset
    move    a2, s3
    .fill 0x8003c83c - ., 0
.org 0x80046b20
    move    a0, s0
    move    a1, a3
    jal     center_offset
    move    a2, s1
    .fill 0x80046b8c - ., 0

.org 0x80028290                     ; was strlen
    jal     banner_length

; Script text: two letters a tick, and the centred-line collector takes single bytes.
.org 0x80040900
    jal     type_char
.org 0x800544bc
    jal     type_char
.org 0x80040638
    beqz    v0, collect_ascii
.org 0x8005062c
    jal     text_end

; Battle messages keep a count of pairs and one of single bytes.
.org 0x800198cc
    jal     msg_advance
    nop
    nop
    nop
.org 0x8002ddd4
    jal     msg_advance
    sw      s0, 0x20(gp)
    nop
    nop
.org 0x8002e514
    jal     msg_advance
    nop
    nop
    nop

; ---------------------------------------------------------------- the name box
; Windows 4..10 are the seven widths of the name box (opcode 95 picks one by the name's length, which tools/insert.py
; sets from the English width). Their text stops at 8 columns and is shown through a sprite of 108 pixels: give them
; 10 columns and 128 pixels (the end of the texture page).
.macro name_columns, window
    .org 0x800ae4d0 + 40 * window + 0x14
    .word 10
.endmacro
    name_columns 4
    name_columns 5
    name_columns 6
    name_columns 7
    name_columns 8
    name_columns 9
    name_columns 10
.org 0x80087464
    .halfword 128

; ---------------------------------------------------------------- the stat labels of the equipment screens
; Each label is two 12x12 sprites, one per kanji, 16 pixels apart: close the gap, so 24 pixels of English read as one
; word. No wider: one screen keeps its equipment list in the next cells of the canvas. Sprite records: x and y in VRAM,
; w, h, then the place.
.macro label_half, address, place
    .org address + 8
    .halfword place
.endmacro
.macro stat_labels, table
    label_half table + 0x020, 22
    label_half table + 0x060, 22
    label_half table + 0x0a0, 22
    label_half table + 0x0e0, 22
    label_half table + 0x120, 22
    label_half table + 0x160, 38        ; the five attributes, after their icon
    label_half table + 0x1a0, 38
    label_half table + 0x1e0, 38
    label_half table + 0x220, 38
    label_half table + 0x260, 38
.endmacro
    stat_labels 0x8009fe60
    stat_labels 0x800a0a00
    stat_labels 0x800a15a0

.include "asm/subs.asm"

    name_entry_patches
    sign_patches

.include "work/gen/textheight.asm"       ; 13 rows for the text sprites (tools/textheight.py)

.close
