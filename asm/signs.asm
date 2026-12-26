; Place signs on the maps: the program takes a name's width for its bytes times 6 (one 12 px cell per pair), which is
; too much for proportional letters: the text stood left of the centre and long names got a frame one piece too wide.
; Included by asm/subs.asm: the routine lies in the unused kanji glyphs; asm/vwf.asm places the patches.

; a0 = string: v0 = its width in pixels, spaces at the end left out
sign_width:
    move    v0, zero
    move    v1, zero                ; v1 = pen, v0 = pen behind the last letter
@@next:
    lbu     t0, 0(a0)
    li      t2, 0x81
    beqz    t0, @@done
    addiu   t1, t0, -0x20
    sltiu   t3, t1, 0x5f
    beqz    t3, @@cell
    nop
    li      t3, widths
    addu    t3, t3, t1
    lbu     t3, 0(t3)
    addiu   a0, a0, 1
    addu    v1, v1, t3
    beqz    t1, @@next              ; a space
    nop
    b       @@next
    move    v0, v1
@@cell:
    lbu     t1, 1(a0)
    addiu   v1, v1, 12
    beqz    t1, @@done
    addiu   a0, a0, 2
    bne     t0, t2, @@letter
    li      t2, 0x40                ; 8140, the full-width space
    beq     t1, t2, @@next
    nop
@@letter:
    b       @@next
    move    v0, v1
@@done:
    jr      ra
    nop

; t0 = where the middle of a sign goes on the map, v0 = 0x800d0000: stores it, moved so that the frame stays on the
; screen. English names often take a wider frame than the place was planned for.
sign_place:
    lw      t2, 0xbd0(gp)           ; frame 0..3: 64, 96, 128, 160 px
    lw      t1, 0xbb8(gp)           ; left edge of the screen on the map
    addiu   t2, t2, 2
    sll     t2, t2, 4               ; half the frame
    addu    t3, t1, t2
    slt     t4, t0, t3
    beqz    t4, @@right
    addiu   t1, t1, 320
    move    t0, t3
@@right:
    subu    t3, t1, t2
    slt     t4, t3, t0
    beqz    t4, @@done
    nop
    move    t0, t3
@@done:
    jr      ra
    sw      t0, 0x5b0(v0)

; The same for the label of an isle: s0 = its box (32, 64, 96, 128 px), stored here as the code replaced did; s4 = its
; place in the lists. Keeps v0.
isle_place:
    li      t0, 0x800d05b0
    addu    t0, t0, s4
    sw      s0, 0x40(t0)            ; 800d05f0
    lw      t3, 0(t0)
    lw      t1, 0xbb8(gp)
    addiu   t2, s0, 1
    sll     t2, t2, 4
    subu    t3, t3, t1              ; on the screen
    slt     t4, t3, t2
    beqz    t4, @@right
    li      t5, 320
    move    t3, t2
@@right:
    subu    t5, t5, t2
    slt     t4, t5, t3
    beqz    t4, @@done
    nop
    move    t3, t5
@@done:
    addu    t3, t3, t1
    jr      ra
    sw      t3, 0(t0)

; Each site: jal strlen, its delay slot, then n * 6 into `size`. sign_frame: the frame's number is (size - 1) / 32;
; frames leave 32 px beside the text, so with 9 for 1 there are still 24. The labels of the islands (0x800313fc) are
; plain boxes without that room: they keep the 1.
.macro sign_site, address, size
    .org address
    jal     sign_width
    .org address + 8
    nop
    nop
    move    size, v0
.endmacro
.macro sign_frame, address, size
    .org address
    addiu   v0, size, -9
.endmacro
; lh v1, 0x1c(record) and the store of v1 to 0x800d05b0; the delay slot loads the next field into v1, as before
.macro sign_place_site, load, store, record
    .org load
    lh      t0, 0x1c(record)
    .org store
    jal     sign_place
.endmacro
; The small plaques of the menus (Talk, Move, ...): 12 layouts from 0x80086c1c, 0xa0 bytes apart, each four pieces of
; 32 bytes: the text, the left end, the right end, eight 8 px tiles between them. Both ends move out by 4 px, so 63 px
; are free instead of 55 (the tiles reach far enough), and the text piece shows 72 px instead of 64.
.macro plaque_patch, number
    .org 0x80086c1c + number * 0xa0 + 0x08
    .halfword 72
    .org 0x80086c1c + number * 0xa0 + 0x2c
    .halfword -4
    .org 0x80086c1c + number * 0xa0 + 0x4c
    .halfword 68
.endmacro
.macro plaque_patches
    plaque_patch 0
    plaque_patch 1
    plaque_patch 2
    plaque_patch 3
    plaque_patch 4
    plaque_patch 5
    plaque_patch 6
    plaque_patch 7
    plaque_patch 8
    plaque_patch 9
    plaque_patch 10
    plaque_patch 11
.endmacro
; The small window of the title menu (Begin Hoshin, Resume Hoshin): three rows of a left end, three 16 px tiles and a
; right end, 80 px wide in all. Now four tiles, and the left end stands 6 px further out: 96 px, 86 free.
.macro title_frame, piece
    .org piece + 0x0c
    .halfword -46
    .org piece + 0x22
    .byte 4
.endmacro
.macro sign_patches
    title_frame 0x8008caa4
    title_frame 0x8008cb04
    title_frame 0x8008cb64
    plaque_patches
    sign_site 0x8002ed1c, s3
    sign_frame 0x8002ed4c, s3
    sign_site 0x8002f324, v1
    sign_frame 0x8002f33c, v1
    sign_site 0x8002f470, s1
    sign_frame 0x8002f48c, s1
    sign_site 0x800313fc, s3
    sign_place_site 0x8002f36c, 0x8002f374, s1
    sign_place_site 0x8002f4b8, 0x8002f4c4, s0
    .org 0x80031448
    jal     isle_place
    ; The map loader ends a name behind the last letter whose NEXT byte is no space, so a name of odd length kept its
    ; filling space ("Enter Diner ?"). Now the letter itself counts.
    .org 0x8003ba58
    andi    v0, v1, 0xff
    ; "No items": drawn at 152, 64 it ran over the seam between the two columns of the list (12 px gap, in the original,
    ; too). Now it stands where the first item would.
    .org 0x80031798
    li      a1, 0x68
    .org 0x800317a0
    li      a2, 0x10
.endmacro
