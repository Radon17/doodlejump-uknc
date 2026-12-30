; Doodle Jump, UKNC / 1801VM2. PPU drives the game and plane 0. CPU draws planes 1+2.
; 320x288, two pages of 320x320. VRAM rows 0..319 form a circular list.
vadr=0o177010
v0=0o177012
v12=0o177014
map=0o177054
csr=0o177716
kbd=0o177700
keys=0o177702
timer=0o177710
reload=0o177712
counter=0o177714
pagea=0x8000
pageb=0xc000
taga=0xb200
tagb=0xf200
bar=0xbc00
hudtags=bar+800
glinta=0xfc00
glintb=0xfe00
head=256
link=422

entry:  mtps #0o340
        mov #1024,sp
        mov #0o1001,map         ; PPU EVNT, keep system ROM visible
        clr 0o177016            ; an all-ones pixel mask clears a full cell
        clr 0o177026            ; enable all three planes
        mov #0o100000,csr
        mov #vblank,0o100
        mov #0o340,0o102
        mov #sample,0o304
        mov #0o340,0o306
        mov #keyevent,0o300
        mov #0o340,0o302
        mov #0o100,kbd
        call maps
        call cpstart
        call tags
mainmenu:
        clr state
        mov #introdata,r0
        mov #savea,r1
        mov #introwords,r2
loadtitle:
        mov r0,vadr
        inc r0
        mov v12,(r1)+
        sob r2,loadtitle
        jmp savea

; 18 non-visible lines after the hardware tag at 0270.
; The last hidden pair sets scale/brightness and the palette.
tags:   mov #head,r0
        mov #16,r1
hidden: clr (r0)+
        mov r0,r2
        add #2,r2
        mov r2,(r0)+
        sob r1,hidden
        bis #2,-2(r0)
        mov #0xff00,(r0)+
        mov #0x16,(r0)+
        clr (r0)+
        mov #head+78,(r0)+
        mov #0xae0f,(r0)+
        mov #0x1bc6,(r0)+
        clr (r0)+
        mov #taga+2,(r0)+
        ; Last two status lines restore scale, brightness and palette
        ; before the variable link to the game. Rows 0..17 follow hudtags.
        mov #head+152,r0
        mov #bar+720,r2
        mov #0xff00,(r0)+
        mov #0x16,(r0)+
        mov r2,(r0)+
        mov #head+166,(r0)+
        mov #0xae0f,(r0)+
        mov #0x1bc6,(r0)+
        add #40,r2
        mov r2,(r0)+
        mov #taga+2,(r0)+
        mov #pagea,r1
        call menuring
        mov #pageb,r1
; Menu and result use line parameters (+2), game lines load all
; eight YRGB entries (+6). Scale and PB/PG/PR persist from the HUD.
menuring:
        mov #params,r4
        mov #2,r5
        br ring
gamering:
        mov #playpal,r4
        tst rgbmode
        beq playready
        add #4,r4
playready:
        mov #6,r5
ring:   mov r1,r0
        add #12800,r0
        mov #320,r2
row:    mov (r4),r3
        call tagword
        mov 2(r4),r3
        call tagword
        mov r1,r3
        call tagword
        add #40,r1
        mov r0,r3
        add #2,r3
        cmp r2,#1
        bne rowlink
        sub #2560,r3
rowlink:add r5,r3
        call tagword
        sob r2,row
        ret
; W D Y G K S C R. Night sky and outline share fixed navy on pen 4.
; Every shade write must leave the low nibble at 1. Only pen 5 varies.
; Red is always at full intensity, including above a wooden platform.
playpal:.word 0xce6f,0xad91,0xae6f,0xcb91
params: .word 0xff00,0x16

; The upper half of plane zero can be under ROM. Use the plane port
; even for row tags so the whole program can leave the ROM mapped.
tagword:mov r0,vadr
        mov r3,v0
        inc r0
        swab r3
        mov r0,vadr
        mov r3,v0
        inc r0
        ret

; Resident sprite maps and screen streams occupy planes 1 and 2 below
; the display pages. Expand backwards, starting after the packed image
; has been copied to low PPU RAM. The CPU waits below byte 1024.
maps:   mov #streamend-1,r0
        mov #mapend-1,r1
        mov #vadr,r4
        mov #v12,r5
mapnext:cmp r1,#512
        bcs mapdone
        mov r0,(r4)
        dec r0
        mov (r5),r2
        bmi mapref
        cmp r2,#0x4800
        bcs maplit
        cmp r2,#0x5000
        bcc mappair
        add #0x3800,r2
        br maplit
        ; 5xxx = consecutive cells, 6xxx/7xxx = one transparent cell.
        ; The decoder walks both the source and the destination backwards.
mappair:mov r2,r3
        bic #0xf000,r2
        asl r2
        add #tiles,r2
        cmp r3,#0x7000
        bcc mappad
        mov r1,(r4)
        dec r1
        mov r2,(r5)
        cmp r3,#0x6000
        bcc mapclear
        sub #2,r2
        br maplit
mapclear:clr r2
        br maplit
mappad: mov r1,(r4)
        dec r1
        clr (r5)
        br maplit
mapref: cmp r2,#0xf800
        bcc maplit
        mov r2,r3
        bic #0xf000,r2
        bic #0x0fff,r3
        cmp r3,#0xf000
        beq maplong
        swab r3
        ash #-4,r3
        sub #6,r3
        inc r2
        br mapcopy
maplong:mov r2,r3
        mov r0,(r4)
        dec r0
        mov (r5),r2
        tst r3
        beq maplit
mapcopy:add r1,r2
maprun: mov r2,(r4)
        dec r2
        mov (r5),-(sp)
        mov r1,(r4)
        dec r1
        mov (sp)+,(r5)
        sob r3,maprun
        br mapnext
maplit: mov r1,(r4)
        dec r1
        mov r2,(r5)
        br mapnext
mapdone:ret

; Copy static streams before the CPU takes over the same physical words.
; VADR indexes a pair of bytes from planes 1 and 2, also one CPU word.
cpstart: mov #cardfrom,r0
        mov #endcard,r1
        mov #cardwords,r2
        call carry
        mov #titlefrom,r0
        mov #splash,r1
        mov #titlewords,r2
        call carry
        mov #tiles,r0
        mov #cpuatlas,r1
        mov #tiles+highbase,r5
        mov #staticwords,r2
        call mirror
        mov #spillbase,r5
        mov #tilewords-staticwords-staticwords,r2
        asr r2
        call mirror
        mov #mcmd,vadr
        clr v12
        mov #job,vadr
        clr v12
        mov #kick,vadr
        mov #1,v12
        ret
mirror: mov (r0)+,r3
        clrb r3
        bisb -1(r0),r3
        mov r1,vadr
        mov r3,v12
        inc r1
        mov r1,vadr
        mov (r5)+,v12
        inc r1
        sob r2,mirror
        ret
carry:  mov r0,vadr
        mov v12,r3
        mov r1,vadr
        mov r3,v12
        inc r0
        inc r1
        sob r2,carry
        ret

; Zero ends a stream. Positive tokens index the PPU dictionary.
; A literal carries run length (7 bits), plane 0 and a second word for 1+2.
; Only the CPU data stream is read. Every output byte is reconstructed
; from the record, even on a cold machine with arbitrary video memory.
; Only the title needs both pages. Decode each run once.
both:   .word 0
unpack: mov #vadr,r4
unext:  mov r0,(r4)
        inc r0
        mov v12,r2
        beq udone
        bmi ulit
        mov runtable-2(r2),r3
        mov runtable-4(r2),r2
        br urun
ulit:   cmp r2,#0x8000
        bne literalrun
        mov r0,(r4)
        mov v12,r0
        br unext
literalrun:
        mov r0,(r4)
        inc r0
        mov v12,r3
urun:   mov r2,r5
        swab r5
        bic #0xff80,r5
        bic #0xff00,r2
        tst both
        bne twins
uput:   mov r1,(r4)
        inc r1
        mov r2,v0
        mov r3,v12
        sob r5,uput
        br unext
twins:  mov r1,(r4)
        mov r2,v0
        mov r3,v12
        add #0x4000,r1
        mov r1,(r4)
        mov r2,v0
        mov r3,v12
        sub #0x3fff,r1
        sob r5,twins
        br unext
udone:  ret

vblank: inc ticks
        rti
; The keyboard reports a full scan on press, but only the row on release.
; Latch short taps, retain the last direction while both keys are down.
keyevent:
        mov r0,-(sp)
        mov r1,-(sp)
        mov keys,r0
        mov r0,r1
        bic #0xfff0,r1
        inc r1
        bic #0xff00,r0
        bit #128,r0
        beq press
        cmp r1,left
        bne relr
        clr left
relr:   cmp r1,right
        bne relf
        clr right
relf:   cmp r1,held
        bne kdone
        clr held
        br kdone
press:  tst editing
        bne recordkey
        cmp r0,#6               ; AR2 always pauses or backs out
        beq kback
        cmp state,#1
        bne checkbind
        cmp r0,#0o152           ; UST
        beq recordkey
        cmp r0,#0o10            ; K1 also opens setup
        bne standard
recordkey:
        mov r0,keyhit
kdone:  mov (sp)+,r1
        mov (sp)+,r0
        rti
checkbind:
        tst bindings
        beq standard
        cmp state,#3
        bne active
        cmp r0,bindings+6       ; same key to resume
        beq kpause
        cmp r0,#0o153
        beq kfire
        br kdone
active: cmp state,#2
        bne standard
        cmp r0,bindings
        beq pleft
        cmp r0,bindings+2
        beq pright
        cmp r0,bindings+4
        beq autofire
        cmp r0,bindings+6
        beq kpause
        br kdone
standard:
        cmp r0,#0o116
        beq pleft
        cmp r0,#0o72
        beq pleft
        cmp r0,#0o47
        bne pr
pleft:  mov r1,left
        mov #-1,tap
        mov #-1,recent
        br kdone
pr:     cmp r0,#0o133
        beq pright
        cmp r0,#0o57
        beq pright
        cmp r0,#0o71
        bne kp
pright: mov r1,right
        mov #1,tap
        mov #1,recent
        br kdone
kp:     cmp r0,#0o53
        beq kpause
        cmp r0,#0o157
        bne karrow
kpause: inc paused
        br kdone
kback:  inc escape
        br kdone
karrow: cmp r0,#0o134
        beq navdown
        cmp r0,#0o154
        bne kselect
        cmp state,#1
        bne autofire
        mov #-1,navigate
        br kdone
navdown:mov #1,navigate
        br kdone
kselect:cmp r0,#0o153
        beq kfire
        cmp r0,#0o113
        beq autofire
        cmp r0,#0o46
        beq autofire
        cmp r0,#0o66
        bne kdone
autofire:mov r1,held
kfire:  inc fire
        br kdone

; PCM from the APK. The ISR consumes one bit per timer event without
; stealing a register from the interrupted renderer.
sample: tst counter
        asr bits
        bcc low
        mov #0o100200,csr
        br nextbit
low:    mov #0o100000,csr
nextbit:dec remain
        bne irqdone
        dec nsamples
        beq mute
        mov #16,remain
sampleptr:
        mov 0,bits
        add #2,sampleptr+2
irqdone:rti
mute:   clr timer
        mov #0o100000,csr
        rti
; For long booster sounds one timer event switches the output once.
; Encoded bytes are signed offsets into the period table. Loading the
; timer from a stopped state also works when a new effect cuts in.
pulse:  mov r0,-(sp)
        clr timer
        tst counter
pulseptr:
        movb 0,r0
        beq pulseend
        bpl pulseoff
        neg r0
        mov #0o100200,csr
        br duration
pulseoff:
        mov #0o100000,csr
duration:
        mov periods-2(r0),reload
        mov #0o101,timer
        inc pulseptr+2
        mov (sp)+,r0
        rti
pulseend:
        mov (sp)+,r0
        br mute
pulses: mov #pulse,0o304
        mov r0,pulseptr+2
        br playtone
sound:  tst silent
        beq audible
        ret
audible:mtps #0o340
        clr timer
        tst counter
        cmp r0,#snd_jump
        beq pulses
        cmp r0,#snd_jetpack1
        beq pulses
        cmp r0,#snd_propeller1
        beq pulses
        cmp r0,#snd_monsterpogodak
        beq pulses
        cmp r0,#snd_pucanje
        beq pulses
        cmp r0,#snd_lomise
        beq pulses
        cmp r0,#snd_bijeli
        beq pulses
        cmp r0,#snd_feder
        beq pulses
        cmp r0,#snd_trampoline
        beq pulses
        mov #sample,0o304
        mov (r0)+,nsamples
        mov (r0)+,bits
        mov r0,sampleptr+2
        mov #16,remain
playtone:mov #122,reload
        mov #0o101,timer
        mtps #0
        ret

state:  .word 0
ticks:  .word 0
left:   .word 0
right:  .word 0
fire:   .word 0
paused: .word 0
bits:   .word 0
remain: .word 0
nsamples: .word 0
held:   .word 0
navigate: .word 0
escape: .word 0
tap:    .word 0
recent: .word 0
silent: .word 0
selected: .word 0
keyhit: .word 0
editing:.word 0
bindings: .space 8
rgbmode:  .word 0

; Each page keeps its own saved pixels and its own cache of stationary
; platforms. Only changed objects are drawn. A scroll changes a single link.
savea=27600
saveb=29300
; Intro code/art becomes the two erase stacks, two raw sprites and a
; table of ring offsets. No table is needed while the menu is visible.
rawhole=31000
rawlens=31448
rowaddr=32128
num=14
stride=10
best:    .word 0
besthi:  .word 0
rng:     .word 0x9241
bonusrng: .word 0x4a37
variables:
frames:  .word 0
score:   .word 0
scorehi: .word 0
scroll:  .word 0
px:      .word 0
py:      .word 0
vx:      .word 0
vy:      .word 0
facing:  .word 0
prevy:   .word 0
sx:      .word 0
lift:    .word 0
cool:    .word 0
flight:  .word 0
jetmode: .word 0
dead:    .word 0
stamp:   .word 0
curpage: .word 0
limit:   .word 0
scratch: .word 0
storeat: .word 0
cache:   .word 0
slot:    .word 0
shift:   .word 0
wide:    .word 0
pitch:   .word 0
top:     .word 0
topx:    .word 0
serial:  .word 0
hatleft: .word 0
jetleft: .word 0
oldval:  .word 0
thousands: .word 0
oncoil:  .word 0
hitseq:  .word 0
hitx:    .word 0
hity:    .word 0
hitstep: .word 0
somersault: .word 0
rollside: .word 0
compress: .word 0
boost:   .word 0
captick: .word 0
caplength: .word 0
bullets: .space 12
; x,y (feet on top), tile pointer, movement, breaking countdown
field:   .space 140
enemy:   .space 10
cachea:  .space 60
cacheb:  .space 60
varend:
seed:
        .word 144,244,pl0,0,0
        .word 200,221,pl0,0,0
        .word 104,200,pl0,0,0
        .word 152,171,pl0,0,0
        .word 208,154,pl3,0,0
        .word 80,132,pl_spring,0,0
        .word 152,108,pl2,0,0
        .word 208,85,pl0,0,0
        .word 112,57,pl0,0,0
        .word 72,29,pl0,0,0
        .word 144,6,pl1,2,0
        .word 200,-24,pl0,0,0

initfield:
        mov curpage,r1
        call gamering
        mov r1,limit
        mov r1,r2
        add #2,r2
        mov #320,r3
        call checkglow
fillpaper:
        mov curpage,r1
        mov #16,-(sp)
sheet:  mov #paper,r0
        call unpack
        dec (sp)
        bne sheet
        tst (sp)+
        ; Repeat the 160-line sky twice on the 320-line ring.
        mov #6400,r3
        br skydraw
menudust:
        mov #4160,r3
skydraw:mov #skyart,r0
        mov #vadr,r4
speck:  mov r0,(r4)
        inc r0
        mov v12,r1
        beq skyend
        mov r1,r5
        add curpage,r1
        mov r0,(r4)
        inc r0
        mov v12,r2
        mov r1,(r4)
        mov r2,v12
        cmp r5,r3
        bcc speck
        add #6400,r1
        mov r1,(r4)
        mov r2,v12
        br speck
skyend: cmp r0,#orbitart
        bne skyfin
        cmp r3,#6400
        beq speck
skyfin: ret

warmup: clr fringa
        clr fringb
        clr oldfoe
        clr lights
        mov #rowaddr,r0
        clr r1
        mov #320,r2
warmrow:mov r1,(r0)+
        add #40,r1
        sob r2,warmrow
        ; Expand the two break poses in the released atlas staging area.
        mov #rawsplit,r5
        mov pl4+4,r0
        mov #104,r1
        call unmask
        mov #rawhole,r5
        mov obj_hole+4,r0
        mov #112,r1
        call unmask
        mov lit_ufo+4,r0
        mov #170,r1
unmask: mov r0,vadr
        inc r0
        mov v12,r3
        beq clearpx
        movb (r3),r4
        mov r4,(r5)+
        mov highbase(r3),(r5)+
        br nextpx
clearpx:clr (r5)+
        clr (r5)+
nextpx: sob r1,unmask
        ret

newgame:
        clr state
        clr paused
        clr escape
        clr fire
        clr tap
        mov #variables,r0
zvars:  clr (r0)+
        cmp r0,#varend
        bne zvars
        ; Colour ownership is public to both pages. Initialise the
        ; two independent sets of links without touching the live menu.
        mov #loctint,r0
        mov #33,r1
initlit:clr (r0)+
        sob r1,initlit
        call warmup
        call bonusinit
        mov #seed,r0
        mov #field,r1
        mov #60,r2
cpseed: mov (r0)+,(r1)+
        sob r2,cpseed
        mov #200,enemy
        mov #46,enemy+2
        mov #obj_ufo,enemy+4
        mov #320,px
        mov #160,sx
        mov #244,py
        mov #-12,vy
        mov #-24,top
        mov #200,topx
        ; Program the private strip once, while the menu is still visible.
        ; The upper half of plane zero is only accessed through the ports.
        mov #bandgrb,r1
        tst rgbmode
        beq programhud
        mov #bandrgb,r1
programhud:
        mov #hudtags,r0
        mov #72,r2
hudword:mov r1,vadr
        inc r1
        mov v12,r3
        call tagword
        sob r2,hudword
        mov #hud,r0
        mov #bar,r1
        call unpack
        mov #pageb,r1
        bit #0x4000,head+78
        beq firsthidden
        mov #pagea,r1
firsthidden:
        mov r1,curpage
        call initfield
        clr savea
        clr saveb
        mov #buffa,vadr
        clr v12
        mov #buffb,vadr
        clr v12
        call selectpage
        call startundo
        call render
        call barrier
        call icegame
        mov head+160,head+72
        mov head+162,head+74
        mov #0x15,head+66
        tst rgbmode
        beq barready
        mov #0x13,head+66
barready:
        mov #hudtags+6,head+78
        call swap
        call initfield
        call selectpage
        call startundo
        call render
        call barrier
        call icegame
        call scoreboard
        clr fire
        mov #2,state
        mov ticks,stamp
        mov #snd_jump,r0
        call sound
loop:   tst paused
        bne stopgame
        tst escape
        bne stopgame
        call selectpage
        call startundo
        call physics
        call render
        call barrier
        call icegame
        call pace
        call swap
        inc frames
        tst dead
        beq loop
        jmp finish
stopgame:
        clr paused
        clr escape
        clr fire
        mov #3,state
        mov #stopbar,r0
        mov #bar,r1
        call unpack
stopwait:
        wait
        tst escape
        beq resumekey
        jmp mainmenu
resumekey:
        tst paused
        bne resume
        tst fire
        beq stopwait
resume: mov #hud,r0
        mov #bar,r1
        call unpack
        call scoreboard
        clr fire
        clr paused
        clr tap
        mov #2,state
        mov ticks,stamp
        br loop
pace:   mov ticks,r0
        sub stamp,r0
        cmp r0,#2
        bge enough
        ; A WAIT immediately after EVNT could sleep for an extra tick.
        br pace
enough: mov ticks,stamp
        ret

selectpage:
        mov #savea,r0
        mov #cachea,cache
        cmp curpage,#pagea
        beq selecta
        mov #saveb,r0
        mov #cacheb,cache
selecta:mov r0,scratch
        add #2,r0
        mov r0,storeat
        mov curpage,limit
        add #12800,limit
        ret
swap:   mov scroll,r0
        ash #3,r0
        add limit,r0
        add #6,r0
        mov r0,link
        mov #0x4000,r0
        xor r0,curpage
        ret
; Only the PPU writes the request. The CPU clears it after the last write.
; Restore runs in parallel with physics on the hidden page.
startundo:
        mov #mcmd,vadr
        ; Mark this restore for a chained meteor command. The CPU may
        ; start the erase while the PPU computes the final scroll.
        mov curpage,r0
        inc r0
        mov r0,v12
        ; This page was the visible page last time. Apply postponed
        ; links only now that it is hidden. No writes during scanout.
        tst relinks
        beq relinked
        clr relinks
        mov #mirrors,r5
        mov limit,r1
        add #62,r1
repair: mov (r5),r3
        beq cleanlink
        mov r1,r0
        call tagword
cleanlink:clr (r5)+
        add #160,r1
        cmp r5,#relinks
        bne repair
relinked:
        ret
job=378                 ; CPU byte 756, distinct from the sky command
barrier:
busy:   mov #mcmd,vadr
        tst v12
        bne busy
waitjob:mov #job,vadr
        tst v12
        bne waitjob
        ret
; The CPU can still be drawing stars when the first sprite arrives.
; Nothing in the side margins aliases a live actor or platform.
post:   call waitjob
        mov #mcmd+1,vadr
        mov r1,v12
        mov #mcmd+2,vadr
        mov r2,v12
        mov #mcmd+3,vadr
        mov wide,v12
        mov #mcmd+4,vadr
        mov pitch,v12
        mov #job,vadr
        mov r0,v12
        ret
restore:
        mov scratch,r5
        mov (r5),r0
        beq restored
        clr (r5)+
        cmp r5,r0
        beq restored
        mov r0,r3
        sub r5,r3
        asr r3
        asr r3
        mov #vadr,r1
        mov #v0,r2
        ; Preserve reverse order when transparent objects overlap.
        asr r3
        bcc rspair
        mov -(r0),(r1)
        mov -(r0),(r2)
        tst r3
        beq restored
rspair: asr r3
        bcc rs
        mov -(r0),(r1)
        mov -(r0),(r2)
        mov -(r0),(r1)
        mov -(r0),(r2)
        tst r3
        beq restored
rs:     mov -(r0),(r1)
        mov -(r0),(r2)
        mov -(r0),(r1)
        mov -(r0),(r2)
        mov -(r0),(r1)
        mov -(r0),(r2)
        mov -(r0),(r1)
        mov -(r0),(r2)
        sob r3,rs
restored:ret

; A sprite is height, width in cells, and a word index in CPU RAM.
; The map holds pointers to resident 8-pixel mask/plane triples.
; Dynamic objects have four two-pixel phases. Rotation uses two phases.
dynamic:
        mov #40,r4
        mov r1,r3
        bic #0xfff9,r3
        asr r3
phaseidx:
        mul (r0),r3
        mul 2(r0),r3
        add 4(r0),r3
        mov r3,shift
        br locate
drawfixed: mov #40,r4
        mov 4(r0),shift
locate: asr r1
        asr r1
        asr r1
        call xy
        mov storeat,r5
        jmp blit
; The full U3 border has only its two side cells in rows 18..31.
; A clipped hull still follows the generic path for its actual height.
lensfull:
        mov #rawlens,r0
        mov #18,r2
        mov #vadr,r3
        mov #v0,r4
        mov #v12,r5
        call qfive
        mov #14,r2
        inc r1
        add #4,r0
rayedge:mov r1,(r3)
        mov (r0)+,(r4)
        mov (r0)+,(r5)
        add #4,r0
        add #2,r1
        mov r1,(r3)
        mov (r0)+,(r4)
        mov (r0)+,(r5)
        add #8,r0
        add #38,r1
        cmp r1,limit
        bcs raynext
        sub #12800,r1
raynext:sob r2,rayedge
        dec r1
        sub #4,r0
        mov #2,r2
        jmp qfive
; Most new scenery has the same width as an existing blue platform.
; Consecutive groups live in local RAM. Keep all three ports in registers.
quick:  neg shift
        cmp (r0),#8
        beq localpic
        ; C2, T2, R1 and H1 share the same last eight rows. The
        ; attachment above them is either 16 or 32 pixels wide.
        mov (r0),r2
        sub #8,r2
        mov shift,r0
        mov #vadr,r3
        mov #v0,r4
        mov #v12,r5
        bit #1,r0
        bne narrow
        call qfourrow
        br basepl
narrow: dec r0
        inc r1
qpair:  mov r1,(r3)
        mov (r0)+,(r4)
        mov (r0)+,(r5)
        inc r1
        mov r1,(r3)
        mov (r0)+,(r4)
        mov (r0)+,(r5)
        add #39,r1
        cmp r1,limit
        bcs qnext
        sub #12800,r1
qnext:  sob r2,qpair
        dec r1
basepl: mov slot,r0
        cmp -4(r0),#-2
        beq stillbase
        mov pl0+4,r0
        neg r0
        mov #8,r2
        jmp qfourrow
stillbase:ret
localpic:
        mov (r0),r2
        mov 2(r0),r3
        mov shift,r0
        mov #v0,r4
        mov #v12,r5
        cmp r3,#4
        beq qfour
        mov #vadr,r3
qfive:  mov r1,(r3)
        mov (r0)+,(r4)
        mov (r0)+,(r5)
        inc r1
        mov r1,(r3)
        mov (r0)+,(r4)
        mov (r0)+,(r5)
        inc r1
        mov r1,(r3)
        mov (r0)+,(r4)
        mov (r0)+,(r5)
        inc r1
        mov r1,(r3)
        mov (r0)+,(r4)
        mov (r0)+,(r5)
        inc r1
        mov r1,(r3)
        mov (r0)+,(r4)
        mov (r0)+,(r5)
        add #36,r1
        cmp r1,limit
        bcs qfiveend
        sub #12800,r1
qfiveend:sob r2,qfive
        ret
qfour:  mov #vadr,r3
qfourrow:
        mov r1,(r3)
        mov (r0)+,(r4)
        mov (r0)+,(r5)
        inc r1
        mov r1,(r3)
        mov (r0)+,(r4)
        mov (r0)+,(r5)
        inc r1
        mov r1,(r3)
        mov (r0)+,(r4)
        mov (r0)+,(r5)
        inc r1
        mov r1,(r3)
        mov (r0)+,(r4)
        mov (r0)+,(r5)
        add #37,r1
        cmp r1,limit
        bcs qfourend
        sub #12800,r1
qfourend:sob r2,qfourrow
        ret
static: mov 4(r0),shift
        bmi quick
        cmp r0,#pl4
        bne wood5
        mov #rawsplit,shift
        br localpic
wood5:  cmp r0,#pl5
        bne fixedfoe
        mov #rawsplit+192,shift
        br localpic
fixedfoe:cmp shift,obj_hole+4
        bne skiplens
        mov #rawhole,shift
        br localpic
skiplens:cmp shift,lit_ufo+4
        bne otherstatic
        mov #rawlens,shift
        cmp r0,#lit_ufo
        bne lenspiece
        jmp lensfull
lenspiece:jmp localpic
otherstatic:
        mov #40,r4
        clr r5
blit:   mov (r0)+,r2
        mov (r0),wide
        sub (r0),r4
        mov r4,pitch
        mov shift,r0
        tst r5
        bne movingpic
        jmp bgrow
movingpic:call post
        mov r2,drows
        ; A reversed somersault uses the same forward loop, with
        ; pitch -40 encoded as +12760 modulo the 12800-byte ring.
        mov pitch,r3
        bpl forward
        add #12800,r3
forward:inc r3
        mov r3,nstep+2
        mov wide,r2
        asl r2
        mov dispatch-2(r2),dotrow+2
        mov #vadr,r2
        mov #v0,r3
        br dotrow
dcol6:  mov r0,(r2)
        inc r0
        mov v12,r4
        beq dskip6
        mov r1,(r2)
        mov (r3),(r5)+
        beq flat6
        bicb 1(r4),(r3)
        bisb (r4),(r3)
        br dst6
flat6:  movb (r4),(r3)
dst6:   mov r1,(r5)+
dskip6: inc r1
dcol5:  mov r0,(r2)
        inc r0
        mov v12,r4
        beq dskip5
        mov r1,(r2)
        mov (r3),(r5)+
        beq flat5
        bicb 1(r4),(r3)
        bisb (r4),(r3)
        br dst5
flat5:  movb (r4),(r3)
dst5:   mov r1,(r5)+
dskip5: inc r1
dcol4:  mov r0,(r2)
        inc r0
        mov v12,r4
        beq dskip4
        mov r1,(r2)
        mov (r3),(r5)+
        beq flat4
        bicb 1(r4),(r3)
        bisb (r4),(r3)
        br dst4
flat4:  movb (r4),(r3)
dst4:   mov r1,(r5)+
dskip4: inc r1
dcol3:  mov r0,(r2)
        inc r0
        mov v12,r4
        beq dskip3
        mov r1,(r2)
        mov (r3),(r5)+
        beq flat3
        bicb 1(r4),(r3)
        bisb (r4),(r3)
        br dst3
flat3:  movb (r4),(r3)
dst3:   mov r1,(r5)+
dskip3: inc r1
dcol2:  mov r0,(r2)
        inc r0
        mov v12,r4
        beq dskip2
        mov r1,(r2)
        mov (r3),(r5)+
        beq flat2
        bicb 1(r4),(r3)
        bisb (r4),(r3)
        br dst2
flat2:  movb (r4),(r3)
dst2:   mov r1,(r5)+
dskip2: inc r1
dcol1:  mov r0,(r2)
        inc r0
        mov v12,r4
        beq dskip1
        mov r1,(r2)
        mov (r3),(r5)+
        beq flat1
        bicb 1(r4),(r3)
        bisb (r4),(r3)
        br dst1
flat1:  movb (r4),(r3)
dst1:   mov r1,(r5)+
dskip1:
nstep:  add #0,r1
        bcs nroll
        cmp r1,limit
        bcs nnext
nroll:  sub #12800,r1
nnext:  dec drows
        beq denddraw
dotrow: jmp 0
denddraw:
        mov r5,storeat
        mov scratch,r4
        mov r5,(r4)
        ret
drows:  .word 0
dispatch: .word dcol1,dcol2,dcol3,dcol4,dcol5,dcol6
; Cached scenery never allocates a save-under buffer.
bgrow:  mov wide,r3
bgcell: mov r0,vadr
        inc r0
        mov v12,r4
        beq bgskip
        mov r1,vadr
        movb (r4),v0
        mov highbase(r4),v12
bgskip: inc r1
        sob r3,bgcell
        add pitch,r1
        cmp r1,limit
        bcs bgnext
        sub #12800,r1
bgnext: sob r2,bgrow
        ret

; Convert byte X and pixel Y into a physical address in the selected page.
xy:     add scroll,r2
        bpl positive
        add #320,r2
positive:cmp r2,#320
        blt within
        sub #320,r2
within: asl r2
        add rowaddr(r2),r1
        add curpage,r1
        ret

; Repaint only the rectangular area vacated by an old static sprite.
rub:    mov (r0)+,r2
        mov (r0),r3
rubrows:mov #-1,r0
        mov #0o177024,r4
        cmp r3,#4
        beq rfour
        mov #vadr,r3
rfive:  mov r1,(r3)
        mov r0,(r4)
        inc r1
        mov r1,(r3)
        mov r0,(r4)
        inc r1
        mov r1,(r3)
        mov r0,(r4)
        inc r1
        mov r1,(r3)
        mov r0,(r4)
        inc r1
        mov r1,(r3)
        mov r0,(r4)
        add #36,r1
        cmp r1,limit
        bcs rfiveend
        sub #12800,r1
rfiveend:sob r2,rfive
        ret
rfour:  mov #vadr,r3
rfourrow:
        mov r1,(r3)
        mov r0,(r4)
        inc r1
        mov r1,(r3)
        mov r0,(r4)
        inc r1
        mov r1,(r3)
        mov r0,(r4)
        inc r1
        mov r1,(r3)
        mov r0,(r4)
        add #37,r1
        cmp r1,limit
        bcs rfourend
        sub #12800,r1
rfourend:sob r2,rfourrow
        ret
; The only variable pen is S. No player, shot, wearable, green ledge
; or background pixel can read it. Unused rows need no cleanup.
; The ring keeps physical rows as the camera scrolls. A wooden ledge
; has ochre grain. The blue inset stops one row above the navy outline.
tint:   cmp 4(r4),#pl1
        beq water
        cmp r0,#pl3
        beq timber
        cmp r0,#pl4
        beq timber
        cmp r0,#pl5
        bne tintdone
timber: mov (r0),r3
        sub #2,r3
        add #2,r2
        ; Pen 5 holds both the grain and the dark edge, on different rows.
        ; The edge starts on row 6, 7 or 9 as the two halves fall apart.
        mov #bark,r0
        cmp r3,#12
        beq stripe
        add #4,r0
        cmp r3,#10
        beq stripe
        add #2,r0
        br stripe
water:  add #4,r2
        mov #metalband,r0
        mov #5,r3
        br solidink
tintdone:ret
foeband:mov enemy+4,r3
        cmp r3,oldfoe
        beq litagain
        mov r3,oldfoe
        mov #2,lights
litagain:tst lights
        beq tintdone
        dec lights
        tst r3
        beq tintdone
newshade:mov enemy+2,r2
        add scroll,r2
        bpl onring
        add #320,r2
onring: cmp r2,#320
        blt setink
        sub #320,r2
setink: asl r2
        cmp r3,#obj_ufo
        bne tear
        mov #ufoband,r0
        mov #26,r3
        br stripe
tear:   cmp r3,#obj_hole
        bne monsterband
        mov #voidink,r0
        mov #28,r3
        br solidink
monsterband:
        cmp r3,#obj_bug
        bne eyeink
        ; A live W3 and the platforms scroll together. Check the full
        ; wing sweep as each page is prepared, not on every flap.
        mov enemy+2,bluey
        sub #2,bluey
        ; The wing sweep spans 24 rows. The longest wood band spans 12.
        mov #35,r5
        call bluelog
        mov r3,clash
        bne tintdone
        sub #4,r2
        bpl wingrows
        add #640,r2
wingrows:mov #metalband,r0
        mov #24,r3
        br solidink
eyeink: mov #metalband,r0
        mov #24,r3
; Uniform materials avoid a table read and a zero test for each line.
solidink:
        mov r3,-(sp)
        asl r2
        asl r2
        add rgbmode,r0
        movb (r0),r1
        mov #v0,r0
        mov limit,r4
        add #2560,r4
        add limit,r2
        add #2,r2
        mov #vadr,r5
fillink:cmp r2,r4
        bcs setpen
        sub #2560,r2
setpen: mov r2,(r5)
        mov r1,(r0)
        add #8,r2
        sob r3,fillink
        br relight
; R2 = twice the physical row. Byte 2 alone selects a new shade.
; A zero leaves the existing shade untouched.
stripe: mov r3,-(sp)
        mov limit,r4
        add #2560,r4
        asl r2
        asl r2
        add limit,r2
        add #2,r2
        add rgbmode,r0
        mov #vadr,r5
band:   cmp r2,r4
        bcs inside
        sub #2560,r2
inside: movb (r0),r1
        beq keeppen
        mov r2,(r5)
        mov r1,v0
keeppen:add #2,r0
        add #8,r2
        sob r3,band
relight:mov (sp)+,r3
        jmp checkglow
oldfoe: .word 0
lights: .word 0
; Low nibble 1 in every written byte keeps the sky navy, even when
; the local colour is black (the centre of the hole). Zero skips a row.
bark:   .word 0x6161,0x6161,0x6161,0x6161,0x6161,0x6161,0x6161,0x6161
        .word 0x4121,0x4121,0x4121,0x4121
metalband: .word 0x9191
; Turquoise glass, cobalt rim, cool metal, violet underside. The
; beam's last eight rows use fixed cyan above a passing blue ledge.
ufoband: .word 0,0,0x3151,0x3151,0x3151,0x9191,0x9191,0x9191
        .word 0x3151,0,0,0,0,0x5131,0,0
        .word 0x5131,0x5131,0xd1b1,0xd1b1,0xd1b1,0xd1b1,0xd1b1,0xd1b1,0xd1b1,0xd1b1
voidink: .word 0x0101

sprposes: .word pl_spring,sp_mid,sp_tall,sp_tall,sp_tall,sp_mid,pl_spring
trposes: .word pl_trampoline,tr_hi,pl_trampoline,tr_hi,tr_hi,tr_top,tr_lo,tr_mid
matline: .word 11,5,6
phases: .word pl1,move2,move4,move6
; Reuse the high-plane copy after the CPU atlas is installed.
rawsplit=27184
; The loader dictionary at 448..831 is dead before entry.
queue=448  ; 15 entries: cache, physical row x 2, object
last:   .word 0
; Command 1 runs on the CPU alongside the PPU's platform pass.
starlight:
        mov #376,vadr
        mov r1,v12
        mov #377,vadr
        mov r2,v12
        mov #mcmd,vadr
        mov #1,v12
        ret

render: mov scroll,r0
        asl r0
        mov rowaddr(r0),r1
        mov frames,r2
        call starlight
        call clearhalo
        call restore
        clr oncoil
        mov #queue,last
        ; A clean object keeps both pointers in registers. Only a
        ; change needs a spill across tinting and the erase routines.
        mov #field,r4
        mov cache,r5
objects:mov 4(r4),r0
        bne occupied
        tst (r5)
        beq untouched
        clr r1
        jmp dirty
occupied:mov (r4),r1
        cmp r0,#pl0
        beq flatstage
        br special
untouched:jmp advance
special:cmp r0,#pl1
        bne aligned
        mov r1,r3
        bic #0xfff9,r3
        mov phases(r3),r0
        br flatstage
aligned:cmp r4,#enemy
        bne bonuspose
        cmp r0,#obj_hole
        beq upper
        cmp r0,#obj_ufo
        bne outside
        cmp captick,#37
        bge outside
        cmp captick,#8
        ble withbeam
        tst enemy+6
        bne outside
        br stagexy
withbeam:mov #lit_ufo,r0
upper:  mov enemy+6,r3
        beq stagexy
        cmp r3,#1
        beq outside
        mov r3,r0
        br stagexy
bonuspose:
        cmp r0,#pl_spring
        beq coil
        cmp r0,#pl_trampoline
        bne stagexy
        mov 8(r4),r3
        beq stagexy
        asl r3
        mov trposes(r3),r0
        cmp r3,#10
        blt stagexy
        mov 2(r4),oncoil
        sub matline-10(r3),oncoil
        br stagexy
coil:   mov 8(r4),r3
        beq descending
        asl r3
        mov sprposes(r3),r0
        br stagexy
descending:
        tst vy
        ble stagexy
        mov sx,r3
        sub (r4),r3
        cmp r3,#7
        blt stagexy
        cmp r3,#25
        bgt stagexy
        mov 2(r4),r3
        sub py,r3
        ble stagexy
        cmp r3,#9
        bge stagexy
        mov #sp_press,r0
        cmp r3,#5
        bge springline
        mov #sp_low,r0
springline:
        mov 2(r4),oncoil
        sub (r0),oncoil
        add #8,oncoil
        br stagexy
flatstage:
        mov 2(r4),r2
        cmp r2,#268
        bge outside
        cmp r2,#-8
        ble outside
        br pixelx
stagexy:mov 2(r4),r2
        cmp r4,#enemy
        beq objxy
        sub (r0),r2
        add #8,r2
objxy:  cmp r2,#268
        bge outside
        mov r2,r3
        add (r0),r3
        bgt onscreen
outside:clr r0
        clr r1
        br look
onscreen:
pixelx: asr r1
        asr r1
        asr r1
        call xy
look:   cmp r0,(r5)
        bne dirty
        cmp r1,2(r5)
        bne dirty
        jmp advance
dirty:  mov r4,slot
        mov r5,cache
        mov r0,-(sp)
        mov r1,-(sp)
        tst r0
        beq unlit
        mov last,r3
        mov r5,(r3)+
        mov r2,(r3)+
        mov r4,(r3)+
        mov r3,last
unlit:  mov (r5),r0
        beq norub
        ; A sliding ledge shifts by at most one byte between visits
        ; to this page. Erase just the old edge that is no longer covered.
        cmp (r0),#8
        beq slideold
        ; Consecutive phases of a spring or mat have the same baseline.
        ; Erase only the exposed strip when the new pose is shorter.
        tst 4(r0)
        bpl rubold
        mov 2(sp),r2
        beq rubold
        tst 4(r2)
        bpl rubold
        cmp (r2),#8
        ble rubold
        mov 4(r2),r3
        add 4(r0),r3
        bit #1,r3
        bne rubold
        mov (r0),r3
        sub (r2),r3
        mov r3,r2
        mul #40,r3
        add 2(r5),r3
        sub r1,r3
        beq samebase
        cmp r3,#12800
        beq samebase
        cmp r3,#-12800
        bne rubold
samebase:
        ; Both extending and compressing keep the green base. Only
        ; compression exposes background that needs clearing.
        mov last,r3
        mov #-2,-4(r3)
        tst r2
        ble keptbase
        mov 2(r5),r1
        mov #4,r3
        call rubrows
keptbase:jmp norub
slideold:tst 4(r0)
        bpl rubold
        mov 2(sp),r2
        beq rubold
        cmp (r2),#8
        bne rubold
        tst 4(r2)
        bpl rubold
        mov 2(r2),r2
        sub 2(r0),r2
        sub 2(r5),r1
        ; Dirty phase, same physical scanlines. The previous tint
        ; still covers them on this page even on a byte boundary.
        cmp r1,#-1
        blt rubold
        cmp r1,#1
        bgt rubold
        tst 6(r4)
        beq slidephase
        mov last,r3
        mov #-1,-4(r3)
slidephase:
        cmp r1,#1
        beq clearleft
        add r1,r2
        bpl norub
        cmp r2,#-1
        blt rubold
        mov 2(r0),r1
        dec r1
        br edge
clearleft:
        clr r1
edge:   add 2(r5),r1
        mov #8,r2
        mov #-1,r3
eraseedge:
        mov r1,vadr
        mov r3,0o177024
        add #40,r1
        cmp r1,limit
        bcs edgenext
        sub #12800,r1
edgenext:
        sob r2,eraseedge
        br norub
rubold: mov 2(r5),r1
        call rub
norub:  mov cache,r5
        mov (sp)+,r1
        mov (sp)+,r0
        mov slot,r4
        mov r1,2(r5)
        mov r0,(r5)
advance:add #4,r5
        add #stride,r4
        cmp r4,#enemy
        bgt alltiles
        jmp objects
alltiles:
        ; Old and new world objects can share physical rows at the seam.
        ; Finish erasing the entire page before committing any new tiles.
        call foeband
        mov #queue,slot
commit: mov slot,r4
        cmp r4,last
        beq committed
        mov (r4)+,r5
        mov (r4)+,r2
        mov (r4)+,r3
        mov r4,slot
        tst r2
        bmi tileinked
        mov r3,r4
        mov r5,cache
        mov (r5),r0
        call tint
        mov cache,r5
tileinked:mov (r5)+,r0
        mov (r5),r1
        call static
        br commit
committed:
        ; A sliding platform must not rub out the hull or the beam.
        tst enemy+6
        beq scenerydone
        call overlay
scenerydone:
        tst captick
        beq regularview
        jmp drawcapture
regularview:
        call drawenemy
        call drawhit
        mov #bullets,slot
balls:  mov slot,r3
        mov (r3),r1
        beq noball
        mov 2(r3),r2
        mov #ball,r0
        call dynamic
noball: add #4,slot
        cmp slot,#field
        bne balls
        cmp py,#292
        blt avatar
        ret
avatar: mov sx,r1
        mov py,r2
        mov somersault,r3
        dec r3
        ble normalpose
        ; Mirror the flip without another set of tiles. The opposite
        ; angle read bottom-up reflects X about the body centre.
        mov #40,r4
        tst rollside
        bpl flipangle
        add #8,r3
        bic #0xfff0,r3
        mov #-40,r4
flipangle:
        mul #6,r3
        mov flipseq(r3),r0
        add flipseq+2(r3),r1
        tst r4
        bpl flipdown
        sub flipseq+4(r3),r2
        sub #23,r2
        br flipx
flipdown:add flipseq+4(r3),r2
flipx:  add #2,r1
        mov r1,r3
        bic #0xfffb,r3
        asr r3
        asr r3
        jmp phaseidx
normalpose:
        mov vy,r4
        tst oncoil
        beq checkgear
        mov oncoil,r2
        mov #-12,r4
checkgear:
        tst flight
        bne side
        cmp cool,#3
        blt side
        mov #dr_up,r0
        sub #8,r1
        cmp r4,#-9
        bgt recoil
        mov #dr_upodskok,r0
recoil: sub (r0),r2
        mov r2,-(sp)
        call dynamic
        mov (sp)+,r2
        sub #12,r2
        mov sx,r1
        sub #10,r1
        mov cool,r3
        sub #3,r3
        asl r3
        mov muzzles(r3),r0
        jmp dynamic
muzzles:.word muzzle2,muzzle2,muzzle1,muzzle0
side:   tst facing
        bmi faceleft
        sub #6,r1
        mov #dr_right,r0
        cmp r4,#-9
        bgt pose
        mov #dr_rightodskok,r0
        br pose
faceleft:
        sub #12,r1
        mov #dr_left,r0
        cmp r4,#-9
        bgt pose
        mov #dr_leftodskok,r0
pose:   sub (r0),r2
        call dynamic
        mov flight,r3
        beq nodude
        dec r3
        cmp r3,#50
        bcs gearphase
        bic #0xfff8,r3
gearphase:asl r3
        mov sx,r1
        mov py,r2
        tst jetmode
        bne pack
        mov hatseq(r3),r0
        sub #10,r1
        sub #33,r2
        jmp dynamic
pack:   sub #18,r2
        mov #pack_right,r0
        sub #14,r1
        tst facing
        bpl tank
        mov #pack_left,r0
        add #20,r1
tank:   mov r3,-(sp)
        call dynamic
        mov (sp)+,r3
        mov fireseq(r3),r0
        mov py,r2
        mov sx,r1
        sub #16,r1
        tst facing
        bpl flame
        add #20,r1
flame:  jmp dynamic
nodude: ret

; The hull and D1 normally use the static cache. Animate the near layer
; independently so a moving wing or a fading ring cannot erase a ledge.
; If the row below can overlap, composite the entire object above it.
overlay:mov enemy+4,r0
        mov enemy,r1
        mov enemy+2,r2
        cmp r0,#obj_hole
        beq lower
        cmp r0,#obj_ufo
        bne nodude
        cmp captick,#37
        bge nodude
        cmp captick,#8
        bgt visible
        mov #lit_ufo,r0
lower:  mov enemy+6,r3
        cmp r3,#1
        beq visible
        add (r3),r2
        add #6,r3
        mov r3,r0
        br visible
drawenemy:
        mov enemy+4,r0
        beq nodude
        cmp r0,#obj_hole
        beq nodude
        mov enemy+2,r2
        cmp r2,#268
        bge nodude
        mov enemy,r1
        mov frames,r3
        cmp r0,#obj_ufo
        bne notbeam
        tst captick
        beq freeray
        ; Continue the current ring phase and arrive at phase 1 in grab6.
        dec r3
        bic #0xfff1,r3
        mov #16,r4
        sub r3,r4
        bic #0xfff1,r4
        add #2,r4
        mov r4,r5
        mul captick,r5
        ash #-3,r5
        add r5,r3
freeray:bic #0xfff1,r3
        mov beamseq(r3),r0
        add #8,r1
        add #18,r2
        br visible
notbeam:cmp r0,#obj_bug
        bne oneeye
        bic #0xfff0,r3
        mul #6,r3
        mov wingseq(r3),r0
        add wingseq+4(r3),r2
        tst clash
        bne bluepose
        br visible
oneeye: bic #0xffc0,r3
        asl r3
        mov eyeseq(r3),r0
visible:cmp r2,#268
        bge nodude
        mov r2,r3
        add (r0),r3
        ble nodude
        jmp drawfixed

drawhit:
        mov hitseq,r4
        beq nodude
        mov hitstep,r3
        mul #6,r3
        add r3,r4
        mov hitx,r1
        mov hity,r2
        add lift,r2
        mov r2,hity
        inc hitstep
        cmp hitstep,#17
        blt nextpose
        clr hitseq
nextpose:
        mov (r4)+,r0
        add (r4)+,r1
        add (r4),r2
        ; batfallseq immediately precedes eyefallseq in tables().
        cmp r4,#eyefallseq
        bcc visible
        mov hitstep,r4
        asl r4
        movb batink-2(r4),r3
        movb batink-1(r4),r5
        br blueclip

; W3 shares pen 5 with wood, the hole and the saucer. Reclaim stale
; colours on the hidden page, but never recolour another active object.
bluepose:
        clr r3
        mov (r0),r5
blueclip:
        cmp r2,#268
        bge bluedone
        mov r2,r4
        add (r0),r4
        ble bluedone
        mov r3,inkskip
        mov r5,inkrows
        add r2,r3
        mov r3,bluey
        add scroll,r3
        bpl penpos
        add #320,r3
penpos: cmp r3,#320
        blt penstart
        sub #320,r3
penstart:ash #3,r3
        add limit,r3
        add #2,r3
        mov limit,r4
        add #2560,r4
        mov r4,bluecap
        ; Skip motion streaks. Check only the body and wings.
penread:cmp r3,r4
        bcs penok
        sub #2560,r3
penok:  mov r3,vadr
        cmpb v0,#0x91
        bne penslow
        add #8,r3
        sob r5,penread
        jmp drawfixed
bluedone:ret

penslow:mov r3,inktag
        ; Rows before the first mismatch were verified in penread.
        mov inkrows,r4
        sub r5,r4
        add r4,inkskip
        add r4,bluey
        mov r5,inkrows
        ; Only the interior (6, 10 or 12 rows) uses the wood tint.
        add #11,r5
        call bluelog
        mov #32767,r4
        tst r3
        bne bluewood
        cmp enemy+4,#obj_ufo
        beq nolog
        cmp enemy+4,#obj_hole
        beq nolog
        ; No other owner. Restore blue without a second sprite pass.
        mov inktag,r3
        mov inkrows,r5
        mov #0x91,r4
penfill:cmp r3,bluecap
        bcs penwrite
        sub #2560,r3
penwrite:mov r3,vadr
        mov r4,v0
        add #8,r3
        sob r5,penfill
        mov r0,-(sp)
        mov r1,-(sp)
        mov r2,-(sp)
        mov r3,r2
        mov inkrows,r3
        call checkglow
        mov (sp)+,r2
        mov (sp)+,r1
        mov (sp)+,r0
        jmp drawfixed
bluewood:mov 4(r3),r4
        mov (r4),logrows
        sub #2,logrows
        mov 2(r3),r4
        add #6,r4
nolog:  mov r4,logend
        asr r1
        asr r1
        asr r1
        call xy
        mov r1,-(sp)
        mov 4(r0),shift
        mov #40,r4
        mov storeat,r5
        call blit
        mov (sp)+,r1
        mov inkskip,r3
        mul #40,r3
        add r3,r1
        cmp r1,limit
        bcs bluemap
        sub #12800,r1
bluemap:mov inkskip,r3
        mul wide,r3
        add shift,r3
        mov r3,r0
        mov inkrows,r2
        mov inktag,r5
bluerow:cmp r5,bluecap
        bcs blueline
        sub #2560,r5
blueline:mov r5,vadr
        cmpb v0,#0x91
        beq blueok
        ; Protect an incoming U3 or D1 only inside its occupied rows.
        cmp enemy+4,#obj_ufo
        beq blueband
        cmp enemy+4,#obj_hole
        bne bluebeam
blueband:mov bluey,r4
        sub enemy+2,r4
        cmp r4,#28
        bcs bluebusy
bluebeam:
        mov logend,r4
        sub bluey,r4
        cmp r4,logrows
        bcs bluebusy
        mov #0x91,v0
        br blueok
bluebusy:mov wide,r3
bluepix:mov r0,vadr
        inc r0
        mov v12,r4
        beq bluenext
        tstb (r4)
        beq bluenext
        ; Only cobalt (101) and red (111) set bit 0 in this sprite.
        ; Clear it on the cobalt pixels to get the fixed navy (100).
        ; Recover the mask for cobalt alone from planes 0 and 1.
        add #cpuatlas-tiles+1,r4
        mov r4,vadr
        movb tiles-cpuatlas-1(r4),r4
        bic v12,r4
        mov r1,vadr
        bicb r4,v0
bluenext:inc r1
        sob r3,bluepix
        add pitch,r1
        br bluewrap
blueok: add wide,r0
        add #40,r1
bluewrap:cmp r1,limit
        bcs bluemore
        sub #12800,r1
bluemore:inc bluey
        add #8,r5
        dec r2
        bne bluerow
        mov r5,r2
        mov inkrows,r3
        jmp checkglow
bluecap:.word 0
bluey:  .word 0

; One wood platform at most in any 56-row interval. R3 returns
; its field entry, or zero. Check all three break poses.
bluelog:mov #field,r3
logloop:mov 2(r3),r4
        add #6,r4
        sub bluey,r4
        cmp r4,r5
        bcc lognext
        mov 4(r3),r4
        cmp r4,#pl3
        beq logret
        cmp r4,#pl4
        beq logret
        cmp r4,#pl5
        beq logret
lognext:add #stride,r3
        cmp r3,#enemy
        bne logloop
        clr r3
logret: ret
clash:  .word 0
logend: .word 0
inkskip:.word 0
inkrows:.word 0
inktag: .word 0
logrows:.word 0
; Captures alone need single-pixel X positions. Stream each row once,
; shifting its four byte planes (mask, 0, 1, 2) into adjacent cells.
; The high bytes feed the next cell. Save each changed address only once.
; A word contains two independent streams, plane zero and its mask.
; Shift both at once, removing carry across the byte boundary.
tails:  .word 0,0x0101,0x0303,0x0707,0x0f0f,0x1f1f,0x3f3f,0x7f7f
capbits:.word 0
capback:.word 0
caphigh:.word 0
caplow: .word 0
mix:    .word 0
subpixel:
        mov r1,r3
        bic #0xfff8,r3
        bne fraction
        jmp drawfixed
fraction:
        mov r3,capbits
        mov r3,capback
        sub #8,capback
        asl r3
        mov tails(r3),caplow
        mov caplow,caphigh
        com caphigh
        asr r1
        asr r1
        asr r1
        call xy
        mov (r0)+,r2
        mov (r0)+,wide
        mov capbits,r3
        swab r3
        add #39,r3
        sub wide,r3
        mov r3,pitch
        mov (r0),r0
        mov storeat,r5
        call post
        bic #0xff00,pitch
        mov r2,drows
caprow: mov wide,shift
        clr mix
capcell:mov r0,vadr
        inc r0
        mov v12,r4
        beq capblank
        mov (r4),r2
        mov r2,r3
        ash capbits,r3
        bic caplow,r3
        bis mix,r3
        ash capback,r2
        bic caphigh,r2
        mov r2,mix
        br capout
capblank:
        mov mix,r3
        clr mix
capout: tst r3
        beq capempty
        mov r1,vadr
        mov v0,(r5)+
        mov r1,(r5)+
        mov r3,r2
        swab r2
        bicb r2,v0
        bisb r3,v0
capempty:
        inc r1
        dec shift
        bgt capcell
        blt capend
        mov mix,r3
        br capout
capend: add pitch,r1
        cmp r1,limit
        bcs capnext
        sub #12800,r1
capnext:dec drows
        bne caprow
        jmp denddraw

; Contact is measured in world coordinates after the final scroll. Only
; the offset from the authored pose is eased out. Never move the scenery.
capdx:  .word 0
capdy:  .word 0
capbias:
        mov sx,capdx
        bic #1,capdx
        sub enemy,capdx
        mov py,capdy
        tst oncoil
        beq capfoot
        mov oncoil,capdy
capfoot:sub enemy+2,capdy
        cmp enemy+4,#obj_ufo
        bne holebias
        sub #20,capdx
        sub #47,capdy
        cmp vy,#-9
        bgt biased
        add #2,capdy
        ret
holebias:
        tst facing
        bpl fromleft
        sub #32,capdx
fromleft:
        sub #21,capdy
        cmp vy,#-9
        bgt biased
        add #2,capdy
biased: ret

; The first D2 pose is identical to the last free pose. Rotation follows
; the approach side. Reach the original curve by the sixteenth step.
drawcapture:
        mov enemy,r1
        mov enemy+2,r2
        mov captick,r3
        dec r3
        cmp enemy+4,#obj_hole
        bne abduct
        tst r3
        bne spinpose
        jmp avatar
spinpose:
        mov #16,r0
        sub r3,r0
        bpl spinscale
        clr r0
spinscale:
        mov #suckseq,r4
        tst facing
        bpl relative
        mov #left_suckseq,r4
        br relative

; During the first eight steps the legs are independent of the U3 beam.
; Move to the intake from the real collision, then stretch the whistle.
abduct: cmp r3,#8
        bge lockon
        call drawenemy
        mov enemy,r1
        add #20,r1
        mov enemy+2,r2
        add #47,r2
        mov captick,r3
        dec r3
        asl r3
        mov easing(r3),r0
        asr r3
        clr r4
        cmp cool,#3
        bge interpolate
        mov #pullseq,r4
        tst facing
        bpl relative
        mov #left_pullseq,r4
relative:
        mul #6,r3
        add r3,r4
interpolate:
        mov r0,r3
        mul capdx,r3
        add #8,r3
        ash #-4,r3
        add r3,r1
        mov r0,r3
        mul capdy,r3
        add #8,r3
        ash #-4,r3
        add r3,r2
        tst r4
        beq noseup
        mov (r4)+,r0
        add (r4)+,r1
        add (r4),r2
        jmp subpixel
; A shot in progress already points upwards. Keep it pointing that way.
noseup: mov #3,cool
        mov sx,-(sp)
        mov r1,sx
        mov #dr_up,r0
        sub #8,r1
        call recoil
        mov (sp)+,sx
        ret
easing: .word 16,15,13,10,7,4,2,0
lockon: sub #8,r3
        cmp r3,#28
        bge depart
        asl r3
        mov grabseq(r3),r0
        add #16,r2
        jmp visible
depart: sub #28,r3
        asl r3
        sub takeoff(r3),r2
        mov #obj_ufo,r0
        jmp visible
takeoff:.word 0,0,0,0,0,2,4,7,12,18,26,34,44,55,67,81,96,112,130,150,172,196,222,250,280,312

; Coordinate unit for X is half a pixel. A tap starts immediately, braking
; takes at most two frames. Keep both inputs so rolling across keys works.
steer:  mtps #0o340
        mov tap,r0
        clr tap
        tst r0
        bne steergo
        mov recent,r0
        tst left
        beq noleft
        tst right
        bne steergo
        mov #-1,r0
        br steergo
noleft: clr r0
        tst right
        beq steergo
        inc r0
steergo:mtps #0
        tst r0
        beq brake
        mov r0,facing
        bmi toleft
        tst vx
        bpl accel
        clr vx
accel:  add #4,vx
        cmp vx,#12
        ble walk
        mov #12,vx
        br walk
toleft: tst vx
        ble accelneg
        clr vx
accelneg:sub #4,vx
        cmp vx,#-12
        bge walk
        mov #-12,vx
        br walk
brake:  tst vx
        beq walk
        bmi brakeleft
        sub #6,vx
        bpl walk
        clr vx
        br walk
brakeleft:
        add #6,vx
        ble walk
        clr vx
walk:   add vx,px
        cmp px,#128
        bge east
        add #384,px
east:   cmp px,#512
        blt xok
        sub #384,px
xok:    mov px,sx
        asr sx
        ret

; Cache the six glyphs in the score panel. The scoreboard is unpacked
; from scratch on entry and resume. Results use a separate area.
digits: .space 12
scoreboard:
        mov #digits,r0
        mov #6,r1
resetdg:clr (r0)+
        sob r1,resetdg
        mov best,r0
        mov besthi,r2
        mov #bar+144,r1
        call number
points: mov score,r0
        mov scorehi,r2
        mov #bar+132,r1
; VM2 has a signed DIV with a 16-bit quotient. Split the 32-bit score
; into two high and four low digits before the radix-10 conversion.
number: mov r0,r3
        tst r2
        bne splitnum
        cmp r3,#10000
        bcs shortnum
splitnum:div #10000,r2
shortnum:
        mov r2,thousands
        mov r3,oldval
        tst r2
        beq fourdigits
        add #4,r1
        cmp r2,#10
        bcs startdigits
        inc r1
        br startdigits
fourdigits:
        cmp r3,#10
        bcs startdigits
        inc r1
        cmp r3,#100
        bcs startdigits
        inc r1
        cmp r3,#1000
        bcs startdigits
        inc r1
startdigits:
        mov #6,r4
numloop:mov oldval,r3
        clr r2
        div #10,r2
        mov r2,oldval
        mov r1,r5
        sub #bar+132,r5
        cmp r5,#6
        bcc paint
        asl r5
        inc r3
        cmp r3,digits(r5)
        beq same
        mov r3,digits(r5)
        dec r3
paint:  mul #10,r3
        mov #digit0,r0
        add r3,r0
        ; Plane 0 switches between pens 0 and 1 on both backgrounds.
        mov #10,r2
digrow: mov r1,vadr
        movb (r0)+,r3
        mov r3,v0
        add #40,r1
        sob r2,digrow
        sub #400,r1
same:   dec r1
        dec r4
        beq numbered
        cmp r4,#2
        bne trailing
        mov thousands,oldval
        clr thousands
trailing:tst oldval
        bne numloop
        tst thousands
        bne numloop
numbered:ret

; Vertical speeds per simulation step. C2 rises by 231 pixels and T2
; by 406, as before. Zero ends the ascent and hands control to gravity.
springpath: .word -24,-24,-24,-23,-22,-20,-18,-16,-14,-12,-10,-8,-6,-4,-3,-2,-1,0
; Two compression steps, then accelerate into the turn on takeoff.
matpath:    .word -10,-20,-25,-27,-27,-26,-26,-25,-24,-23,-22,-21
            .word -20,-19,-18,-16,-14,-12,-10,-8,-6,-4,-2,-1,0
physics:tst compress
        beq rotate
        dec compress
        clr lift
        jmp update
rotate: tst somersault
        beq drive
        inc somersault
        cmp somersault,#16
        ble drive
        clr somersault
drive:  call steer
        call shoot
        mov py,prevy
        tst flight
        beq gravity
        dec flight
        mov #-11,vy
        tst jetmode
        beq gravity
        mov #-17,vy
gravity:add vy,py
        mov boost,r0
        beq ordinary
        mov (r0)+,vy
        beq apex
        mov r0,boost
        br rise
apex:   clr boost
        br rise
ordinary:inc vy
        tst vy
        ble rise
        call landing
rise:   call creatures
        cmp py,#292
        blt scrollup
        inc dead
        ret
scrollup:
        clr lift
        cmp py,#118
        bge world
        mov #118,lift
        sub py,lift
        mov #118,py
        sub lift,scroll
        bpl plus
        add #320,scroll
plus:   mov lift,r0
        asl r0
        sub r0,hatleft
        sub r0,jetleft
        add r0,score
        adc scorehi
        cmp scorehi,#15
        bcs countok
        cmp score,#0x423f
        blos countok
        mov #0x423f,score
countok:call points
        add lift,top
        add lift,enemy+2
world:  jmp update

shoot:  mov #bullets,r4
stepball:
        tst (r4)
        beq overball
        sub #15,2(r4)
        bpl overball
        clr (r4)
overball:add #4,r4
        cmp r4,#field
        bne stepball
        tst cool
        beq readyball
        dec cool
        ret
readyball:
        tst fire
        bne findball
        tst held
        beq nofire
findball:clr fire
        mov #bullets,r4
find:   tst (r4)
        beq launch
        add #4,r4
        cmp r4,#field
        bne find
        ret
launch: mov sx,(r4)
        sub #2,(r4)
        mov py,2(r4)
        add vy,2(r4)
        sub #34,2(r4)
        mov #6,cool
        ; One speaker. Keep the motor audible when firing in flight.
        tst flight
        bne nofire
        mov #snd_pucanje,r0
        call sound
nofire: ret

; The landing test uses both feet positions so even a long fall cannot
; skip a thin platform. A broken or white ledge disappears independently.
nearfeet:.word 0
landing:
        mov py,nearfeet
        add #9,nearfeet
        mov #field,r4
land:   mov 4(r4),r0
        beq other
        cmp r0,#pl4
        beq other
        cmp r0,#pl5
        beq other
        mov 2(r4),r2
        cmp prevy,r2
        bgt other
        cmp r2,nearfeet
        bgt other
        ; The mat stands nine pixels above the ledge. Outside its
        ; active width the ordinary landing line still applies.
        cmp r0,#pl_trampoline
        bne ledgeline
        mov sx,r1
        sub (r4),r1
        cmp r1,#4
        blt ledgeline
        cmp r1,#28
        bgt ledgeline
        sub #9,r2
        cmp py,r2
        blt other
        sub #3,r2
        mov r2,py
        mov #8,8(r4)
        mov #2,compress
        mov #matpath,r1
        mov #snd_trampoline,r0
        br boosted
ledgeline:
        cmp py,r2
        blt other
        mov sx,r1
        sub (r4),r1
        cmp r1,#-4
        blt other
        cmp r1,#36
        bgt other
        cmp r0,#pl3
        bne solid
        mov #pl4,4(r4)
        mov #4,8(r4)
        mov #snd_lomise,r0
        call sound
other:  add #stride,r4
        cmp r4,#enemy
        bne land
        ret
solid:  mov r2,py
        mov #-12,vy
        cmp r0,#pl2
        bne booster
        clr 4(r4)
        mov #snd_bijeli,r0
        jmp sound
booster:cmp r0,#pl_jet
        bne prop
        mov #50,flight
        mov #1,jetmode
        mov #pl0,4(r4)
        mov #snd_jetpack1,r0
        jmp sound
prop:   cmp r0,#pl_hat
        bne springtest
        clr jetmode
        mov #36,flight
        mov #pl0,4(r4)
        mov #snd_propeller1,r0
        jmp sound
springtest:
        cmp r0,#pl_spring
        bne regular
        cmp r1,#7
        blt regular
        cmp r1,#25
        bgt regular
        mov #7,8(r4)
        sub #9,py
        mov #springpath,r1
        mov #snd_feder,r0
boosted:mov (r1)+,vy
        mov r1,boost
        jmp sound
regular:mov #snd_jump,r0
        jmp sound

creatures:
        mov enemy+4,r5
        beq cen
        mov enemy,r3
        mov enemy+2,r2
        mov 2(r5),r1
        ash #3,r1
        add r3,r1
        mov (r5),r0
        cmp r5,#obj_ufo
        bne objectsize
        mov #16,r0
objectsize:
        add r2,r0
        cmp r5,#obj_hole
        beq contact
        mov #bullets,r4
hit:    cmp (r4),r3
        blt miss
        cmp (r4),r1
        bgt miss
        cmp 2(r4),r2
        blt miss
        cmp 2(r4),r0
        bgt miss
        clr (r4)
        cmp r5,#obj_ufo
        beq defeated
        mov #batfallseq,hitseq
        cmp r5,#obj_bug
        beq markhit
        mov #eyefallseq,hitseq
markhit:mov enemy,hitx
        mov enemy+2,hity
        clr hitstep
        br defeated
miss:   add #4,r4
        cmp r4,#field
        bne hit
contact:tst flight
        bne cen
        cmp sx,r3
        blt cen
        cmp sx,r1
        bgt cen
        cmp py,r2
        blt cen
        add #17,r0
        cmp r5,#obj_ufo
        bne outsidebeam
        add #11,r3
        sub #11,r1
        cmp sx,r3
        blt outsidebeam
        cmp sx,r1
        bgt outsidebeam
        add #17,r0
outsidebeam:
        cmp py,r0
        bgt cen
        cmp r5,#obj_hole
        beq defeatedplayer
        cmp prevy,r2
        bgt defeatedplayer
        mov #-14,vy
        mov r2,py
defeated:
        clr enemy+4
        mov #snd_monsterpogodak,r0
        jmp sound
defeatedplayer:
        inc dead
cen:    ret

update: mov lift,r3
        mov #field,r4
scan:   mov 4(r4),r0
        beq skipold
        add r3,2(r4)
        cmp 2(r4),#280
        bge discard
        tst 8(r4)
        beq slide
        cmp r0,#pl_spring
        beq coilstep
        cmp r0,#pl_trampoline
        bne splitwood
        cmp 8(r4),#6
        bne coilstep
        mov facing,rollside
        mov #1,somersault
coilstep:
        dec 8(r4)
        br skipold
splitwood:
        dec 8(r4)
        beq discard
        cmp 8(r4),#2
        bne skipold
        mov #pl5,4(r4)
        br skipold
discard:clr 4(r4)
        br skipold
slide:  tst 6(r4)
        beq skipold
        add 6(r4),(r4)
        cmp (r4),#64
        ble bounce
        cmp (r4),#224
        blt skipold
bounce: neg 6(r4)
skipold:add #stride,r4
        cmp r4,#enemy
        bne scan
        cmp enemy+2,#270
        blt checkheight
        clr enemy+4
checkheight:
        cmp top,#7
        blt worlddone
        mov #field,r4
vacant: tst 4(r4)
        beq spawn
        add #stride,r4
        cmp r4,#enemy
        bne vacant
worlddone:ret

; Flight thresholds are signed distances in score units. Crossing zero
; makes a bonus due. Advancing the old target preserves the overshoot.
bonusinit:
        mov #2000,r2
        call drawrange
        add #1000,r1
        mov r1,hatleft
        mov #12000,r2
        sub r1,r2
        call drawrange
        add hatleft,r1
        mov r1,jetleft
        br spacejet

; Uniform in [0,r2). Full-period 16-bit generator independent of geometry.
; Fold the upper byte into the low one, reject the incomplete last bucket.
drawrange:
        clr r0
        mov #-1,r1
        div r2,r0
        com r1
        mov r1,r3
againrng:
        mov bonusrng,r1
        mul #25173,r1
        add #13849,r1
        mov r1,bonusrng
        mov r1,r0
        swab r0
        bic #0xff00,r0
        xor r0,r1
        cmp r1,r3
        bcc againrng
        clr r0
        div r2,r0
        ret

nextflight:
        mov #10000,r2
        call drawrange
        add r2,r1
        ret
newjet: mov #pl_jet,4(r4)
        call nextflight
        add r1,jetleft
spacejet:
        mov jetleft,r0
        sub hatleft,r0
        ble spaced
        cmp r0,#2000
        bge spaced
        add #2000,jetleft
spaced: ret
newhat: mov #pl_hat,4(r4)
        call nextflight
        add r1,hatleft
        mov hatleft,r0
        sub jetleft,r0
        ble spaced
        cmp r0,#3800
        bge spaced
        add #3800,hatleft
        ret

; The next main platform is 26..41 rows above the previous one.
; Limit horizontal separation, including when a fragile extra ledge appears.
spawn:  inc serial
        call random
        bic #0xfff0,r0
        add #26,r0
        sub r0,top
        mov top,2(r4)
        clr 6(r4)
        clr 8(r4)
        call random
        bic #0xfff0,r0
        sub #8,r0
        ash #3,r0
        add topx,r0
        cmp r0,#64
        bge belowmax
        add #80,r0
belowmax:cmp r0,#224
        ble placed
        sub #80,r0
placed: mov r0,(r4)
        mov r0,topx
        mov #pl0,4(r4)
        mov serial,r0
        bic #0xfff8,r0
        cmp r0,#7
        beq fragile
        tst jetleft
        bmi newjet
        tst hatleft
        bmi newhat
        mov #100,r2
        call drawrange
        cmp r1,#90
        blos plain
        mov #pl_spring,4(r4)
        mov serial,r0
        bic #0xfff8,r0
        cmp r0,#2
        beq spaced
        call drawrange
        cmp r1,#81
        blt spaced
        cmp jetleft,#800
        ble spaced
        cmp hatleft,#800
        ble spaced
        mov #pl_trampoline,4(r4)
        ret
plain:  mov serial,r0
        bic #0xfff8,r0
        cmp r0,#2
        bne extras
moving: mov #pl1,4(r4)
        mov #2,6(r4)
        cmp (r4),#160
        blt spawnend
        neg 6(r4)
        ret
fragile:mov #pl2,4(r4)
        ret
extras: bit #3,serial
        bne tryenemy
        mov #field,r3
free2:  tst 4(r3)
        beq brown
        add #stride,r3
        cmp r3,#enemy
        bne free2
        ret
brown:  mov #pl3,4(r3)
        clr 6(r3)
        clr 8(r3)
        mov top,2(r3)
        add #12,2(r3)
        mov #208,(r3)
        cmp topx,#144
        blt spawnend
        mov #72,(r3)
spawnend:ret
tryenemy:
        ; The falling monster owns the single hazard slot for 17
        ; poses. A platform can still spawn while that slot is busy.
        tst hitseq
        bne spawnend
        tst enemy+4
        bne spawnend
        ; A cached hull or hole still owns the slot until both pages
        ; have erased it. Do not rebuild two large hazards in one tick.
        tst cachea+56
        bne spawnend
        tst cacheb+56
        bne spawnend
        mov #72,enemy
        cmp topx,#144
        bge foe
        mov #208,enemy
foe:    clr oldfoe
        mov top,enemy+2
        call random
        bic #0xfffc,r0
        asl r0
        mov foes(r0),enemy+4
        clr enemy+6
        ; A sliding ledge may cross the bottom of the beam or the hole.
        ; Keep the upper rows in the page cache. Only the part that can
        ; intersect a platform needs an animated save-under and restore.
        mov #lit_ufo,r5
        cmp enemy+4,#obj_ufo
        beq clipping
        cmp enemy+4,#obj_hole
        bne spawnend
        mov #obj_hole,r5
clipping:
        mov (r5),r3
        mov #field,r4
nearby: mov 4(r4),r0
        beq further
        mov 2(r4),r1
        sub top,r1
        ble further
        add #8,r1
        sub (r0),r1
        cmp r0,#pl_spring
        beq extend
        cmp r0,#pl3
        beq extend
        cmp r0,#pl_trampoline
        bne gap
        sub #2,r1
        br gap
extend: sub #6,r1
gap:    cmp r1,r3
        bge further
        tst 6(r4)
        bne covered
        mov (r4),r2
        sub enemy,r2
        cmp r2,#40
        bge further
        cmp r2,#-32
        ble further
covered:mov r1,r3
further:add #stride,r4
        cmp r4,#enemy
        bne nearby
        cmp r3,(r5)
        beq fullcache
        tst r3
        ble fullover
        ; Two descriptor pairs let the other page erase the previous
        ; hazard even when its replacement is already on screen.
        mov #paira+pairb,r4
        sub lastpair,r4
        mov r4,lastpair
        mov r4,enemy+6
        mov r3,(r4)+
        mov 2(r5),(r4)+
        mov 4(r5),(r4)+
        mov (r5),r1
        sub r3,r1
        mov r1,(r4)+
        mov 2(r5),(r4)+
        mul 2(r5),r3
        add 4(r5),r3
        mov r3,(r4)
fullcache:ret
fullover:inc enemy+6
        ret
lastpair:.word pairb
paira:  .space 12
pairb:  .space 12
foes:   .word obj_blob,obj_hole,obj_ufo,obj_bug
random: mov rng,r0
        asl r0
        bcc randok
        mov #0x002d,r1
        xor r1,r0
randok: mov r0,rng
        swab r0
        ret

finish: mov #4,state
        cmp enemy+4,#obj_hole
        bne tryabduct
        cmp py,#292
        bge ordinaryfall
        mov #25,caplength
        mov #snd_pada,r0
        br capstart
tryabduct:
        cmp enemy+4,#obj_ufo
        bne ordinaryfall
        cmp py,#292
        bge ordinaryfall
        mov #62,caplength
        mov #snd_usaugateufo,r0
capstart:
        call sound
        clr fire
        clr escape
        ; Complete an interrupted somersault around the contact point.
        tst somersault
        beq capready
        clr cool
        mov rollside,facing
rollout:add #2,somersault
        cmp somersault,#16
        bgt rolled
        call capframe
        br rollout
rolled: clr somersault
capready:
        call capbias
captureloop:
        inc captick
        call capframe
        tst fire
        bne endcapture
        tst escape
        bne endcapture
        cmp captick,caplength
        blt captureloop
        br endcapture
capframe:
        call selectpage
        call startundo
        call render
        call barrier
        call icegame
        call pace
        jmp swap
endcapture:
        br record
ordinaryfall:
        mov #snd_pada,r0
        call sound
record:
        cmp scorehi,besthi
        bcs placecard
        bhi high
        cmp score,best
        blos placecard
high:   mov scorehi,besthi
        mov score,best
placecard:
        mov curpage,r1
        call menuring
        call fillpaper
        mov #endcard,r0
        mov curpage,r1
        add #3200,r1
        call unpack
        call menudust
        mov score,r0
        mov scorehi,r2
        mov curpage,r1
        add #5020,r1
        call number
        mov best,r0
        mov besthi,r2
        mov curpage,r1
        add #5940,r1
        call number
        mov #0x16,head+66
        mov curpage,r0
        add #12802,r0
        mov r0,head+78
        clr fire
        clr escape
        mov #5,state
repeat: wait
        tst escape
        beq retry
        jmp mainmenu
retry:  tst fire
        beq repeat
        add ticks,bonusrng
        jmp newgame

; Plane 0 adds a cool halo only on ink 4 (navy) and only on rows
; where ink 5 is blue. Never retint the ring. The unused loader RAM
; after the tile queue holds two lists of up to 39 touched cells.
fringa=544
fringb=624
fringe: mov #fringa,r5
        cmp curpage,#pagea
        beq frdone
        mov #fringb,r5
frdone: ret
clearhalo:
        call fringe
        mov #vadr,r4
frprev: mov (r5)+,r0
        beq frdone
        mov r0,(r4)
        clr v0
        br frprev

skybar: .word 0
tagend: .word 0
shades:
        .word 0x1317,0x1611,0x1517,0x1611,0x1217,0x1610,0x1417,0x1610
        .word 0x1517,0x1611,0x1317,0x1611,0x1417,0x1610,0x1217,0x1610
loctint=head+80         ; two bytes per binding, nonzero if not uniform
mirrors=head+112        ; changed links for the other bank
relinks=head+144        ; mirrors has exactly one word per binding
; Check only bindings whose inherited colour bytes may have changed.
; R2 points just past the affected band at offset 2, R3 is its height.
; The last preceding candidate starts at 20*k+7. Four parameter rows
; follow it. Include the palette row itself in the overlap.
checkglow:
        mov r2,r1
        sub limit,r1
        ; 8*(320-8)-2: add one ring before subtracting the first
        ; parameter row and its 2-byte pen offset. Keep DIV unsigned.
        add #2494,r1
        clr r0
        div #160,r0
        ash #-3,r1
        mov r3,r2
        add #4,r2
        sub r1,r2
        ble glowdone
        mov #vadr,r4
glowline:
        bic #0xfff0,r0
        mov r0,-(sp)
        mov r0,r5
        ash #5,r5
        add #glinta+2,r5
        cmp limit,#taga
        beq ruled
        add #512,r5
ruled:  mul #160,r0
        add #58,r1
        add limit,r1
        mov r1,(r4)
        movb v0,r3
        mov r1,r0
        add #8,r0
        mov r0,(r4)
        cmpb v0,r3
        bne noglint
        add #8,r0
        mov r0,(r4)
        cmpb v0,r3
        bne noglint
        add #8,r0
        mov r0,(r4)
        cmpb v0,r3
        bne noglint
        add #8,r0
        mov r0,(r4)
        cmpb v0,r3
        bne noglint
        clr r3
        br comparelight
noglint:mov #1,r3
comparelight:
        mov (sp),r0
        asl r0
        cmp limit,#taga
        beq localflag
        inc r0
localflag:
        tst state
        beq startlight
        cmpb r3,loctint(r0)
        beq nextglow
startlight:
        movb r3,loctint(r0)
        bic #1,r0
        tst loctint(r0)
        bne straight
        mov r5,r3
        mov #512,r5
        br joinrow
straight:mov r1,r3
        add #12,r3
        mov #0x4000,r5
joinrow:
        add #4,r1
        tst state
        beq localjoin
        xor r3,r5
        mov r5,mirrors(r0)
        mov r5,relinks
localjoin:mov r1,r0
        call tagword
nextglow:mov (sp)+,r0
        dec r0
        sub #20,r2
        bgt glowline
glowdone:ret

icegame:mov limit,skybar
        br frstart
icemenu:clr skybar
frstart:call fringe
        mov #373,vadr
        mov v12,r4
        beq frstop
        mov #374,vadr
        mov v12,r2
        bpl frhot
        asl r2
frhot:  mov #pairfog,r1
        cmp r4,#1
        bne frsolo
        add #26,r2
        mov r2,r3
        add #26,r2
        br frclip
frsolo: mov #icefog,r1
        add #34,r2
        mov r2,r3
        add #34,r2
frclip: cmp r3,#80
        bge frstop
        cmp r2,#80
        ble frleft
        mov #80,r2
frleft: tst r3
        bpl frdiff
        clr r3
frdiff: sub r3,r2
        ble frstop
        add r3,r1
        add r3,r1
        add r3,r1
        asr r2
        mov r2,r3
        mov #370,vadr
        mov v12,r2
        add curpage,r2
        mov skybar,r0
        beq frloop
        add #2,r0
        mov r0,tagend
        add #2560,tagend
        mov scroll,r4
        ash #3,r4
        add r4,r0
        mov scroll,r4
        asl r4
        add rowaddr(r4),r2
frloop: tst r0
        beq frmen
        mov (r1)+,r4
        add r0,r4
        bcs frtagwrap
        cmp r4,tagend
        bcs frtag
frtagwrap:sub #2560,r4
frtag:  mov r4,vadr
        cmpb v0,#0x91
        beq frok
        add #4,r1
        br frnext
frmen:  add #2,r1
frok:   mov (r1)+,r4
        add r2,r4
        bcs frcellwrap
        cmp r4,limit
        bcs frtest
frcellwrap:sub #12800,r4
frtest: mov r4,vadr
        mov r4,(r5)
        mov v12,r4
        bit (r1),r4
        bne frskip
        swab r4
        bit (r1),r4
        beq frskip
        add #2,r5
        bis (r1)+,v0
        br frnext
frskip: add #2,r1
frnext: sob r3,frloop
frstop: clr (r5)
        ret
icefog:
        .word 784,3920,1,768,3840,2,760,3800,4,752,3760,8
        .word 744,3720,16,736,3680,32,728,3640,64,720,3600,128
        .word 712,3561,1,696,3481,2,688,3441,4,680,3401,8
        .word 672,3361,16,664,3321,32,656,3281,64,648,3241,128
        .word 640,3202,1,632,3162,2,616,3082,4,608,3042,8
        .word 600,3002,16,592,2962,32,584,2922,64,576,2882,128
        .word 568,2843,1,560,2803,2,544,2723,4,536,2683,8
        .word 528,2643,16,520,2603,32,512,2563,64,504,2523,128
        .word 496,2484,1,488,2444,2,472,2364,4,464,2324,8
        .word 456,2284,16,448,2244,32,440,2204,64,432,2164,128
pairfog:
        .word 1192,5960,1,1184,5920,2,1176,5880,4,1168,5840,8
        .word 1160,5800,16,1160,5800,32,1152,5760,64,1144,5720,128
        .word 1136,5681,1,1136,5681,2,1128,5641,4,1120,5601,8
        .word 1112,5561,16,1104,5521,32,1104,5521,64,1096,5481,128
        .word 1088,5442,1,1080,5402,2,1080,5402,4,1072,5362,8
        .word 1064,5322,16,1056,5282,32,1048,5242,64,1048,5242,128
        .word 1040,5203,1,1032,5163,2,1024,5123,4,1024,5123,8
        .word 1016,5083,16,1008,5043,32,1000,5003,64,992,4963,128
        .word 992,4964,1,984,4924,2,976,4884,4,968,4844,8
        .word 960,4804,16,960,4804,32,952,4764,64,944,4724,128
