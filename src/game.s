; Doodle Jump, UKNC / 1801VM2. PPU owns both the display list and the game.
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
head=256
link=422

entry:  mtps #0o340
        mov #1024,sp
        mov #0o1001,map         ; PPU EVNT, keep system ROM visible
        clr 0o177026            ; enable all three planes
        mov #0o100000,csr
        mov #vblank,0o100
        mov #0o340,0o102
        mov #sample,0o304
        mov #0o340,0o306
        mov #keyevent,0o300
        mov #0o340,0o302
        mov #0o100,kbd
        call tags
mainmenu:
        clr state
        clr selected
        mov #splash,r0
        mov #pagea,r1
        call unpack
        call menuprint
        mov #0x16,head+66
        mov #taga+2,head+78
        mov #head,0o272
        clr fire
        clr navigate
        clr tap
        clr escape
        mov #1,state
        mtps #0
title:  wait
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
refresh:call menuprint
        br title
accept: tst fire
        beq title
        clr fire
        tst selected
        bne toggle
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

; Palette indices stay fixed. Swap the red and green outputs in YRGB
; and the corresponding brightness bits in the gameplay status bar.
menuprint:
        mov #0xce0f,r0
        mov #0x1da6,r1
        mov #txt_grb,r2
        tst rgbmode
        beq setpalette
        mov #0xae0f,r0
        mov #0x1bc6,r1
        mov #txt_rgb,r2
setpalette:
        mov r0,head+72
        mov r0,head+160
        mov r1,head+162
        add #3,r1               ; menu swatch #4 uses blue (9) in place of olive (6)
        mov r1,head+74
        mov r2,r0
        mov #pagea+8097,r1
        call menuvalue
        mov #pagea+6781,r1
        mov #txt_on,r0
        tst silent
        beq menuon
        mov #txt_off,r0
menuon: call menuvalue
        clr r5
cursor: mov marks(r5),r1
        mov #arrow,r0
        mov selected,r2
        asl r2
        cmp r5,r2
        beq hasmark
        mov #nomark,r0
hasmark:mov #16,r3
arrloop:movb (r0)+,r4
        mov r1,vadr
        mov r4,v0
        swab r4
        bic #255,r4
        mov r4,v12
        add #40,r1
        sob r3,arrloop
        add #2,r5
        cmp r5,#6
        bne cursor
        ret
marks:  .word pagea+5528,pagea+6728,pagea+8048
nomark: .space 16
; Black text on blank paper uses only bitplane zero, six bytes per row.
menuvalue:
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
        ; 20 status lines. Hidden tag sets blue paper, last two restore
        ; the game colours and scale before following the scroll link.
        mov #bar,r2
        mov #18,r1
status: mov r2,(r0)+
        add #40,r2
        mov r0,r3
        add #2,r3
        mov r3,(r0)+
        sob r1,status
        bis #2,-2(r0)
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
        mov #taga,r0
        call ring
        mov #pageb,r1
        mov #tagb,r0
ring:   mov r0,r5
        add #2,r5
        mov #320,r2
row:    mov #0xff00,r3
        call tagword
        mov #0x16,r3
        call tagword
        mov r1,r3
        call tagword
        add #40,r1
        mov r0,r3
        add #4,r3
        cmp r2,#1
        bne rowlink
        mov r5,r3
rowlink:call tagword
        sob r2,row
        ret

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

; Zero ends a stream. Positive tokens index the PPU dictionary.
; A literal carries run length (7 bits), plane 0 and a second word for 1+2.
; Only the CPU data stream is read. Every output byte is reconstructed
; from the record, even on a cold machine with arbitrary video memory.
unpack: mov #vadr,r4
unext:  mov r0,(r4)
        inc r0
        mov v12,r2
        beq udone
        bmi ulit
        mov runtable-2(r2),r3
        mov runtable-4(r2),r2
        br urun
ulit:   mov r0,(r4)
        inc r0
        mov v12,r3
urun:   mov r2,r5
        swab r5
        bic #0xff80,r5
        bic #0xff00,r2
uput:   mov r1,(r4)
        inc r1
        mov r2,v0
        mov r3,v12
        sob r5,uput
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
press:  cmp r0,#0o116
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
        bne kesc
kpause: inc paused
        br kdone
kesc:   cmp r0,#6
        bne karrow
        inc escape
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
kdone:  mov (sp)+,r1
        mov (sp)+,r0
        rti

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
sound:  tst silent
        beq audible
        ret
audible:mtps #0o340
        clr timer
        tst counter
        mov (r0)+,nsamples
        mov (r0)+,bits
        mov r0,sampleptr+2
        mov #16,remain
        mov #122,reload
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
rgbmode:  .word 0

; Each page keeps its own saved pixels and its own cache of stationary
; platforms. Only changed objects are drawn. A scroll changes a single link.
savea=28200
saveb=29600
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
        mov #hud,r0
        mov #bar,r1
        call unpack
        mov #pageb,curpage
        mov #paper,r0
        mov curpage,r1
        call unpack
        clr savea
        clr saveb
        call selectpage
        call render
        mov head+162,head+74
        mov #0x15,head+66
        tst rgbmode
        beq barready
        mov #0x13,head+66
barready:
        mov #head+80,head+78
        call swap
        mov #paper,r0
        mov #pagea,r1
        call unpack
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
        call restore
        call physics
        call render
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
        wait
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
        add #2,r0
        mov r0,link
        mov #0x4000,r0
        xor r0,curpage
        ret
restore:
        mov scratch,r5
        mov (r5),r0
        beq restored
        add #2,r5
rs:     mov -6(r0),vadr
        mov -(r0),v12
        mov -(r0),0o177012
        tst -(r0)
        cmp r5,r0
        bne rs
restored:ret

; Dynamic objects: choose one of four 2-pixel phases. Save just the
; affected bytes before masked compositing, then undo in reverse order.
dynamic:
        mov r1,r3
        bic #0xfff9,r3
        asr r3
        mul (r0),r3
        mul 2(r0),r3
        mul #6,r3
        mov r3,shift
        asr r1
        asr r1
        asr r1
        call xy
        mov storeat,r5
        br blit
; R0 = sprite, R1 = screen address. Row end wraps in the page.
static: clr shift
        mov #31300,r5
blit:   mov (r0)+,r2
        mov (r0)+,wide
        mov #40,pitch
        sub wide,pitch
        add shift,r0
dy:     mov wide,r3
dx:     mov r1,vadr
        mov r1,(r5)+
        mov 0o177012,(r5)+
        mov v12,(r5)+
        mov (r0)+,r4
        bic r4,0o177012
        bis (r0)+,0o177012
        bic r4,v12
        bis (r0)+,v12
        inc r1
        sob r3,dx
        add pitch,r1
        cmp r1,limit
        bcs dnowrap
        sub #12800,r1
dnowrap:sob r2,dy
        cmp r5,#31300
        bcc nocache
        mov r5,storeat
        mov scratch,r4
        mov r5,(r4)
nocache:ret

; Convert byte X and pixel Y into a physical address in the selected page.
xy:     add scroll,r2
        bpl positive
        add #320,r2
positive:cmp r2,#320
        blt within
        sub #320,r2
within: mov r3,-(sp)
        mov r2,r3
        mul #40,r3
        add r3,r1
        add curpage,r1
        mov (sp)+,r3
        ret

; Repaint only the rectangular area vacated by an old static sprite.
rub:    mov (r0)+,r2
        mov (r0),wide
rubline:mov wide,r3
        clr r4
paint:  mov r1,vadr
        mov r4,0o177012
        mov r4,v12
        inc r1
        sob r3,paint
        add #40,r1
        sub wide,r1
        cmp r1,limit
        bcs rubnext
        sub #12800,r1
rubnext:sob r2,rubline
        ret
phases: .word pl1,move2,move4,move6
queue:  .space 64
last:   .word 0
render: mov #queue,last
        mov #field,slot
objects:mov slot,r4
        mov 4(r4),r0
        clr r1
        tst r0
        beq look
        mov (r4),r1
        cmp r0,#pl1
        bne aligned
        mov r1,r3
        bic #0xfff9,r3
        mov phases(r3),r0
aligned:ash #-3,r1
        mov 2(r4),r2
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
onscreen:call xy
look:   mov cache,r5
        cmp r0,(r5)
        bne dirty
        cmp r1,2(r5)
        beq advance
dirty:  mov r0,-(sp)
        mov r1,-(sp)
        mov (r5),r0
        beq norub
        mov 2(r5),r1
        call rub
norub:  mov cache,r5
        mov (sp)+,r1
        mov (sp)+,r0
        mov r1,2(r5)
        mov r0,(r5)
        beq advance
        mov last,r4
        mov r0,(r4)+
        mov r1,(r4)+
        mov r4,last
advance:add #4,cache
        add #stride,slot
        cmp slot,#enemy
        ble objects
        ; Old and new world objects can share physical rows at the seam.
        ; Finish erasing the entire page before committing any new tiles.
        mov #queue,slot
commit: mov slot,r4
        cmp r4,last
        beq committed
        mov (r4)+,r0
        mov (r4)+,r1
        mov r4,slot
        call static
        br commit
committed:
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
        bge nodude
        mov sx,r1
        mov py,r2
        tst flight
        bne side
        cmp cool,#3
        blt side
        mov #dr_up,r0
        sub #7,r1
        br pose
side:   tst facing
        bmi faceleft
        sub #6,r1
        mov #dr_right,r0
        cmp vy,#-9
        bgt pose
        mov #dr_rightodskok,r0
        br pose
faceleft:
        sub #12,r1
        mov #dr_left,r0
        cmp vy,#-9
        bgt pose
        mov #dr_leftodskok,r0
pose:   sub (r0),r2
        mov r2,-(sp)            ; top of the selected pose
        call dynamic
        mov (sp)+,r2
        tst flight
        beq nodude
        mov sx,r1
        tst jetmode
        bne pack
        mov #obj_hat,r0
        bit #1,frames
        beq spin
        mov #obj_spin,r0
spin:   sub #8,r1
        sub #7,r2               ; cover the crown, leave both eyes clear
        jmp dynamic
pack:   mov py,r2
        mov #obj_jet,r0
        bit #1,frames
        beq exhaust
        mov #obj_exhaust,r0
exhaust:sub #12,r1
        tst facing
        bpl rocket
        add #14,r1
rocket: sub #16,r2
        jmp dynamic
nodude: ret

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

scoreboard:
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
        div #10000,r2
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
numloop:mov r4,-(sp)
        mov r1,-(sp)
        mov oldval,r3
        clr r2
        div #10,r2
        mov r2,oldval
        mul #40,r3
        mov #digit0,r0
        add r3,r0
        mov #10,r2
        mov #1,r3
        call drawraw
        mov (sp)+,r1
        dec r1
        mov (sp)+,r4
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

physics:call steer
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
        inc vy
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
        sub #31,2(r4)
        mov #6,cool
        mov #snd_pucanje,r0
        call sound
nofire: ret

; The landing test uses both feet positions so even a long fall cannot
; skip a thin platform. A broken or white ledge disappears independently.
landing:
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
        cmp r0,#pl_trampoline
        bne tryspring
        cmp r1,#4
        blt regular
        cmp r1,#28
        bgt regular
        sub #7,py
        mov #-28,vy
        mov #snd_trampoline,r0
        jmp sound
tryspring:
        cmp r0,#pl_spring
        bne regular
        cmp r1,#7
        blt regular
        cmp r1,#25
        bgt regular
        sub #9,py
        mov #-21,vy
        mov #snd_feder,r0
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

update: mov #field,r4
scan:   mov 4(r4),r0
        beq skipold
        add lift,2(r4)
        cmp 2(r4),#280
        bge discard
        tst 8(r4)
        beq slide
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
        add ticks,bonusrng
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
        tst enemy+4
        bne spawnend
        mov #72,enemy
        cmp topx,#144
        bge foe
        mov #208,enemy
foe:    mov top,enemy+2
        call random
        bic #0xfffc,r0
        asl r0
        mov foes(r0),enemy+4
        ret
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
        mov #snd_pada,r0
        call sound
        cmp scorehi,besthi
        bcs placecard
        bhi high
        cmp score,best
        blos placecard
high:   mov scorehi,besthi
        mov score,best
placecard:
        mov #paper,r0
        mov curpage,r1
        call unpack
        mov #endcard,r0
        mov curpage,r1
        add #3200,r1
        call unpack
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
        jmp newgame
