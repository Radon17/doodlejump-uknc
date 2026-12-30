; The CPU keeps this menu image alongside the graphics streams.
; Copy it into the two idle save-under buffers on every return to the title.
; At play time those buffers belong exclusively to the sprite renderer.
blank=30620
portrait=31100
intro:  clr fringa
        clr fringb
        mov #buffa,vadr
        clr v12
        mov #buffb,vadr
        clr v12
        clr selected
        clr keyhit
        clr scene
        mov #pagea,curpage
        cmp 0o272,#head
        beq returnpage
        ; Cold boot still shows the black loader tag. Fill both pages.
        inc both
        br fillpage
        ; On return, preserve the paused game or the score card until
        ; the menu is complete. A scrolling game links via the HUD.
returnpage:
        mov head+78,r0
        cmp r0,#hudtags+6
        bne findback
        mov link,r0
findback:
        bit #0x4000,r0
        bne fillpage
        mov #pageb,curpage
        inc scene
fillpage:
        mov scene,skytime
        tst both
        bne keepmenu
        mov curpage,r1
        call menuring
keepmenu:mov #splash,r0
        mov curpage,r1
        call unpack
        call menudust
        tst both
        beq portraitready
        mov #pageb,curpage
        call menudust
        mov #pagea,curpage
portraitready:
        ; Cache one copy of the large hero, surrounded by paper above
        ; and below. A moving source window repaints the whole jump.
        mov #blank,r0
        mov #1074,r2            ; blank..32767, under ROM is never used
whiten: clr (r0)+
        sob r2,whiten
        mov #portrait,r0
        mov curpage,r1
        add #2768,r1
        mov #46,r2
readhero:
        mov #5,r3
readcol:mov r1,vadr
        inc r1
        mov v0,(r0)+
        mov v12,(r0)+
        sob r3,readcol
        add #35,r1
        sob r2,readhero
        mov #2,guidepages
        mov #2,repaint
        call compose
        clr fire
        clr navigate
        clr tap
        clr escape
        mov ticks,stamp
        mtps #0
        call pace
        call present
        mov #head,0o272
        mov #1,state
        tst both
        bne primed
        ; The old picture is now hidden. Prepare the other menu page.
        mov curpage,r1
        call menuring
        mov #splash,r0
        mov curpage,r1
        call unpack
        call menudust
primed: clr both
title:  call compose
        call pace
        call present
        tst keyhit
        bne configure
        tst editing
        bne title
        tst escape
        beq checknav
        clr escape
        clr selected
        br refresh
checknav:
        tst navigate
        bne change
        tst tap
        beq accept
        clr tap
        tst selected
        bne toggle
        br title
change: add navigate,selected
        clr navigate
        tst selected
        bpl nextopt
        mov #2,selected
nextopt:cmp selected,#3
        blt refresh
        clr selected
refresh:mov #2,repaint
        br title
accept: tst fire
        beq title
        clr fire
        tst selected
        bne toggle
        mov #taga+2,head+78
        add ticks,bonusrng
        call makeglints
        jmp newgame
toggle: mov #1,r0
        cmp selected,#2
        bne audioopt
        xor r0,rgbmode
        br refresh
audioopt:
        xor r0,silent
        mov #snd_jump,r0
        call sound
        br refresh

; Editing is modal. The interrupt only latches a scan code, so changing
; assignments can never move the menu cursor or launch a game.
; Offsets 2,4,6,8 select an action. Offset 10 asks for confirmation.
draft:  .space 8
prompt: .word askkey
configure:
        mov keyhit,r0
        clr keyhit
        tst editing
        bne processkey
        mov #draft,r1
        mov #4,r2
erase:  clr (r1)+
        sob r2,erase
        clr paused
        clr navigate
        clr tap
        clr fire
        clr left
        clr right
        clr held
        br kbadvance
processkey:
        cmp r0,#6               ; AR2 discards all pending assignments
        beq leavekeys
        cmp r0,#0o11            ; K2 restores the original key aliases
        bne assign
        clr bindings
        clr bindings+2
        clr bindings+4
        clr bindings+6
        br leavekeys
assign: cmp editing,#10
        bne candidate
        cmp r0,#0o153
        bne leavewait
        mov #draft,r1
        mov #bindings,r2
        mov #4,r3
kbcommit: mov (r1)+,(r2)+
        sob r3,kbcommit
leavekeys:
        clr editing
        br redraw
candidate:
        mov #reserved,prompt
        tstb keymap(r0)
        beq redraw
        mov #conflict,prompt
        ; UKNC releases report only the low four bits. Two keys in
        ; one row cannot be tracked independently, even if different.
        mov editing,r1
rowcheck:
        sub #2,r1
        beq available
        mov draft-2(r1),r2
        xor r0,r2
        bit #15,r2
        beq redraw
        br rowcheck
available:
        mov editing,r1
        mov r0,draft-2(r1)
kbadvance:
        add #2,editing
        mov #askkey,prompt
redraw: mov #2,guidepages
        mov #2,repaint
leavewait:
        jmp title

; The editable guide lives in plane zero. Draw only when the text
; changes, once on each page. The left column stays in the background.
guidepages:.word 0
guide:  mov #howto,r0
        tst editing
        beq headline
        mov #binding,r0
        cmp editing,#10
        bne headline
        mov #confirm,r0
headline:
        mov curpage,r1
        add #9330,r1
        mov #20,r2
        call keytext
        clr r5
keyrow: mov defaults(r5),r0
        mov bindings(r5),r3
        tst editing
        bne pending
        tst bindings
        beq drawname
        br lookup
pending:mov prompt,r0
        mov editing,r3
        sub #2,r3
        cmp r3,r5
        beq drawname
        mov draft(r5),r3
lookup: clr r0
        bisb keymap(r3),r0
        add #keynames,r0
drawname:
        mov r5,r1
        mul #180,r1
        add #9809,r1
        add curpage,r1
        mov #nomark,r2
        mov editing,r3
        sub #2,r3
        cmp r5,r3
        bne markrow
        mov #caret,r2
markrow:mov #7,r4
keymark:mov r1,vadr
        movb (r2)+,r3
        mov r3,v0
        swab r3
        bisb -1(r2),r3
        mov r3,v12
        add #40,r1
        sob r4,keymark
        sub #269,r1
        mov #10,r2
        call keytext
        add #2,r5
        cmp r5,#8
        blt keyrow
        ret
caret:  .word 0x0c04,0x3c1c,0x0c1c,0x0004
defaults:.word default0,default1,default2,default3

; Zero terminates a string and supplies blank cells to the end of a row.
keytext:mov r5,-(sp)
keycell:movb (r0),r3
        beq padding
        inc r0
padding:mul #7,r3
        add #keyfont,r3
        mov #7,r4
keyline:mov r1,vadr
        movb (r3)+,r5
        mov r5,v0
        add #40,r1
        sob r4,keyline
        sub #279,r1
        sob r2,keycell
        mov (sp)+,r5
        ret

; Palette indices stay fixed. Swap the red and green outputs in YRGB
; and the corresponding brightness bits in the gameplay status bar.
menuprint:
        mov #0xce0f,r0
        mov #0xad91,r1
        mov #txt_grb,r2
        tst rgbmode
        beq setpalette
        mov #0xae0f,r0
        mov #0xcb91,r1
        mov #txt_rgb,r2
setpalette:
        mov r0,head+160
        mov r1,head+162
        ; At line 128 the one-plane menu text needs black on pen 1.
        ; The upper illustration keeps the ochre shadow on the player.
        mov r2,-(sp)
        mov curpage,r0
        add #13822,r0
        mov r1,r2             ; pen 4 stays navy across the split
        call titlesplit
        mov (sp)+,r0
        mov #8097,r1
        call menuvalue
        mov #6781,r1
        mov #txt_on,r0
        tst silent
        beq menuon
        mov #txt_off,r0
menuon: call menuvalue
        clr r5
cursor: mov marks(r5),r1
        add curpage,r1
        mov #arrow,r0
        mov selected,r2
        asl r2
        tst editing
        bne hidemark
        cmp r5,r2
        beq hasmark
hidemark:mov #nomark,r0
hasmark:mov #16,r3
arrloop:movb (r0)+,r4
        mov r1,vadr
        mov r4,v0
        swab r4
        bisb -1(r0),r4
        mov r4,v12
        add #40,r1
        sob r3,arrloop
        add #2,r5
        cmp r5,#6
        bne cursor
        tst guidepages
        beq guideready
        dec guidepages
        jmp guide
guideready:ret
titlesplit:
        mov r0,r3
        add #8,r3
        call tagword
        mov head+160,r3
        call tagword
        mov r2,r3
        jmp tagword
marks:  .word 5528,6728,8048
nomark: .space 16
; Black text on blank paper uses only bitplane zero, six bytes per row.
menuvalue:
        add curpage,r1
        mov #14,r2
valrow: mov #6,r3
valcol: movb (r0)+,r4
        mov r1,vadr
        mov r4,v0
        inc r1
        sob r3,valcol
        add #34,r1
        sob r2,valrow
        ret
arrow:  .word 0x0301,0x0f07,0x3f1f,0xff7f,0x7fff,0x1f3f,0x070f,0x0103
drawraw:
        mov r3,r5
rry:    mov r5,r3
rrx:    mov r1,vadr
        mov (r0)+,0o177012
        mov (r0)+,v12
        inc r1
        sob r3,rrx
        sub r5,r1
        add #40,r1
        sob r2,rry
        ret


; A 64-frame pantomime. Update the hidden page before publishing the new link.
scene:   .word 0
shown:   .word 0
repaint: .word 0
present:mov #0x16,head+66
        mov #playpal,r0
        tst rgbmode
        beq upperinks
        add #4,r0
upperinks:mov (r0)+,head+72
        mov (r0),head+74
        mov skytime,shownsky
        inc skytime
        mov scene,shown
        mov curpage,r0
        add #12802,r0
        mov r0,head+78
        mov #0x4000,r0
        xor r0,curpage
        inc scene
        bic #0xffc0,scene
        ret

shownsky:.word 0
skytime:.word 0
compose:mov #mcmd,vadr
        mov curpage,v12
        call clearhalo
        call barrier
        mov curpage,limit
        add #12800,limit
        call twinkle
        tst repaint
        beq jumpart
        dec repaint
        call menuprint
jumpart:mov scene,r3
        movb motion(r3),r3
        mul #20,r3
        mov #portrait-480,r0   ; 24 rows of headroom, 20 bytes per row
        add r3,r0
        mov curpage,r1
        add #1808,r1           ; x=64, y=45, width=40
        mov #70,r2
        mov #5,r3
        call drawraw
        ; Tuck the four feet and leave the body unchanged in flight.
        mov scene,r3
        movb motion(r3),r3
        cmp r3,#6
        blt oldball
        mul #40,r3
        mov curpage,r1
        add #4368,r1
        sub r3,r1
        mov #portrait+880,r0
        mov #6,r2
        mov #5,r3
        call drawraw

        ; This page last showed scene-2. Erase only the old pellet
        ; and the bat's previous 32x20 bounding box, before either moves.
oldball:mov scene,r3
        sub #29,r3
        cmp r3,#18
        bcc flutter
        mov curpage,r1
        add #3413,r1
        add r3,r1
        mov #blank,r0
        mov #5,r2
        mov #1,r3
        call drawraw
flutter:mov scene,r3
        sub #2,r3
        bic #0xffc0,r3
        movb hover(r3),r3
        mul #40,r3
        mov curpage,r1
        add #27,r1
        add r3,r1
        mov #blank,r0
        mov #20,r2
        mov #4,r3
        call drawraw
        mov scene,r3
        movb hover(r3),r3
        mul #40,r3
        mov curpage,r1
        add #27,r1
        add r3,r1
        mov scene,r3
        bic #0xfff0,r3
        mul #6,r3
        mov wingseq(r3),r0
        call static

        ; A spinning propeller and one shot while the hero is standing.
        mov #blank,r0
        mov curpage,r1
        add #4019,r1
        mov #7,r2
        mov #4,r3
        call drawraw
        mov scene,r3
        bic #0xfff8,r3
        asl r3
        mov rotors(r3),r0
        mov curpage,r1
        add #4019,r1
        call static
        mov scene,r3
        sub #27,r3
        cmp r3,#18
        bcc mtwait
        mov curpage,r1
        add #3413,r1
        add r3,r1
        mov #ball,r0
        call static

mtwait: call barrier
        jmp icemenu

twinkle:mov #stars,r4
        mov scene,r3
        asr r3
        mov r3,blink
spark:  mov (r4)+,r1
        beq painted
        add curpage,r1
        mov blink,r3
        movb light(r3),r0
        cmp scene,#3
        bcs lightup
        dec r3
        bic #0xffe0,r3
        cmpb light(r3),r0
        beq dim
lightup:add #glows,r0
        mov #7,r2
        mov #1,r3
        call drawraw
dim:    add #7,blink
        bic #0xffe0,blink
        br spark
painted:clr r1
        mov skytime,r2
        jmp starlight
blink:  .word 0
rotors: .word hat0,hat1,hat2,hat3,hat3,hat4,hat5,hat0

; Four physical scanlines per binding. Parameter tags keep the preceding
; YRGB palette. Last row restores the normal levels before the next
; explicit colour load. Only called while the title bank is still live.
makeglints:
        mov #glinta,r0
        mov #pagea+320,r1
        mov #taga+102,r4
glintbank:
        mov #16,r2
glintpair:
        mov r2,r5
        bic #0xfffc,r5
        asl r5
        asl r5
        add #shades,r5
        tst rgbmode
        beq glintword
        add #16,r5
glintword:
        mov #0xff00,r3
        call tagword
        movb (r5)+,r3
        call tagword
        mov r1,r3
        add #40,r1
        call tagword
        mov r0,r3
        add #4,r3
        cmpb -1(r5),#0x16
        beq glintlast
        call tagword
        br glintword
glintlast:mov r4,r3
        call tagword
        add #640,r1
        add #160,r4
        sob r2,glintpair
        cmp r0,#glintb
        bne glintsready
        mov #pageb+320,r1
        mov #tagb+102,r4
        br glintbank
glintsready:ret
