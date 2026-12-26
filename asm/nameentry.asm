; Name and password entry in Latin letters (docs/re/text.md, "Name entry"). The grids are full-width Latin in
; SCP/MAIN/S12 (tools/insert.py, name_entry), two bytes a cell like the kana they replace; this patches the program:
; 6 characters for the name too, "Sosho" as the default, the accepted name stored one byte a letter, and the
; kanji page cut to one group (it holds the digits).
; Included by asm/subs.asm: assembled into the unused kanji glyphs, keeps the current .org.

NAME_DEFAULT_LEN equ 5

; a0 = destination, a1 = the typed name: full-width letters and digits become ASCII, anything else is copied
name_copy:
    lbu     t0, 0(a1)
    lbu     t1, 1(a1)
    beqz    t0, @@done
    addiu   a1, a1, 2
    li      t2, 0x82
    bne     t0, t2, @@pair
    nop
    addiu   t2, t1, -0x4f           ; digits 824F..8258
    sltiu   t3, t2, 10
    bnez    t3, @@one
    addiu   t2, t1, -0x1f
    addiu   t2, t1, -0x60           ; A..Z 8260..8279
    sltiu   t3, t2, 26
    bnez    t3, @@one
    addiu   t2, t1, -0x1f
    addiu   t2, t1, -0x81           ; a..z 8281..829A
    sltiu   t3, t2, 26
    bnez    t3, @@one
    addiu   t2, t1, -0x20
@@pair:
    sb      t0, 0(a0)
    sb      t1, 1(a0)
    b       name_copy
    addiu   a0, a0, 2
@@one:
    sb      t2, 0(a0)
    b       name_copy
    addiu   a0, a0, 1
@@done:
    jr      ra
    sb      zero, 0(a0)

; put the default name into the entry buffer
name_default:
    li      t0, default_name
    li      t1, 0x800f1710
@@next:
    lbu     t2, 0(t0)
    addiu   t0, t0, 1
    sb      t2, 0(t1)
    bnez    t2, @@next
    addiu   t1, t1, 1
    jr      ra
    nop

default_name:
    .byte 0x82, 0x72, 0x82, 0x8f, 0x82, 0x93, 0x82, 0x88, 0x82, 0x8f, 0, 0     ; Sosho, full width

.align 4

; ---------------------------------------------------------------- the patches, placed by asm/vwf.asm outside any area
.macro button_x, site
    .org site
    addiu   a1, zero, 0xdc
.endmacro

.macro name_entry_patches
; "Reset" is 27 px and the button column shows 24 from where the kanji began: start the two lower buttons 4 px earlier
; (every place that draws them)
    button_x 0x80032efc
    button_x 0x80032f10
    button_x 0x80033030
    button_x 0x80033044
    button_x 0x80033064
    button_x 0x80033148
    button_x 0x8003315c
    button_x 0x8003317c
    button_x 0x8004d424
    button_x 0x8004d43c
    button_x 0x8004d470
    button_x 0x8004d484
    button_x 0x8004d4a4

.org 0x80032168
    sh      zero, 0xcfa(gp)   ; TEMPTEST
; 6 characters for the name (the password already has 6)
.org 0x8003218c
    addiu   v1, zero, 6

; the default name when the screen opens in name mode, and on the reset button
.org 0x80032d30
    jal     name_default
    nop
    .fill 0x80032d50 - ., 0
    addiu   v0, zero, NAME_DEFAULT_LEN
.org 0x800330e8
    jal     name_default
    nop
    .fill 0x80033108 - ., 0
    addiu   v0, zero, NAME_DEFAULT_LEN
.org 0x8004d38c
    jal     name_default
    nop
    .fill 0x8004d3ac - ., 0
    addiu   v0, zero, NAME_DEFAULT_LEN

; the accepted name, both copies
.org 0x80032e8c
    jal     name_copy
.org 0x80032e98
    jal     name_copy

; the kanji page: one group instead of 44, and its padding is a full-width space (the original stored the bytes
; swapped, which our renderer would draw as "@")
.org 0x80032360
    ori     s4, zero, 0x4081
.org 0x800324b8
    slti    v0, s0, 1
.org 0x800324c4
    addiu   v0, zero, 1
.org 0x80032a0c
    slti    v0, v0, 1
.org 0x80032a84
    addiu   v0, zero, 0
.org 0x8004d0a8
    addiu   v0, zero, 0
.org 0x8004d1e4
    slti    v0, v0, 1
.endmacro
