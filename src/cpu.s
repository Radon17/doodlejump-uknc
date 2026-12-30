; Second VM2, user mode. The launchers pass control here after the PPU has
; expanded the shared maps and released the title stream's storage.
cmd=704
dest=706
rows=708
width=710
step=712
cols=714
origin=716
cap=718
base=720
skypos=752
skyframe=754
job=756
cpuentry:
        mov #0o176640,r4
again:  mov cmd,r0
        bmi undo
        beq checkjob
        jmp sky
checkjob:mov job,r0
        beq again
sprite: asl r0
        mov dest,r1
        mov rows,r2
        cmp step,#256
        bge shifted
lines:  mov width,cols
pixel:  mov (r0)+,r3
        beq skip
        asl r3
        mov r1,(r4)
        mov r1,(r5)+
        mov 2(r4),(r5)+
        beq solid
        bic remote(r3),2(r4)
        bis remote+2(r3),2(r4)
        br skip
solid:  mov remote+2(r3),2(r4)
skip:   inc r1
        dec cols
        bne pixel
        add step,r1
        cmp r1,cap
        bcs noend
        sub #12800,r1
noend:  cmp r1,origin
        bcc good
        add #12800,r1
good:   sob r2,lines
saved:  mov base,r0
        mov r5,(r0)
        tst cmd
        bne done
        clr job
        br again
done:   clr cmd
        br again
undo:   bic #1,r0
        mov r0,origin
        add #12800,r0
        mov r0,cap
        mov #buffa,r5
        cmp origin,#0x8000
        beq first
        mov #buffb,r5
first:  mov r5,base
        mov (r5),r0
        clr (r5)+
        tst r0
        beq undone
        cmp r5,r0
        beq undone
next:   mov -4(r0),(r4)
        mov -(r0),2(r4)
        tst -(r0)
        cmp r5,r0
        bne next
undone: bit #1,cmd
        beq done
        ; Odd page command stays busy until the PPU publishes the
        ; actual scroll and frame with command 1. Menu uses even pages.
queued: tst cmd
        bmi queued
        jmp sky

; For a capture, high byte of step is a sub-cell displacement, 1..7.
; Treat planes 1 and 2 as parallel eight-bit streams. Apply the same
; displacement to the repeated opaque mask and carry into a final cell.
offset=722
back=724
lowmask=726
himask=728
bitsleft=730
maskleft=732
count=734
shifted:movb step+1,r3
        clrb step+1
        mov r3,offset
        mov r3,back
        sub #8,back
        asl r3
        mov edge(r3),lowmask
        mov lowmask,himask
        com himask
        mov r2,count
newrow: mov width,cols
        clr bitsleft
        clr maskleft
pull:   mov (r0)+,r3
        beq empty
        asl r3
        mov remote(r3),r2
        mov remote+2(r3),r3
        mov r3,-(sp)
        mov r2,r4
        ash offset,r2
        bic lowmask,r2
        bis maskleft,r2
        ash back,r4
        bic himask,r4
        mov r4,maskleft
        mov (sp)+,r4
        ash offset,r3
        bic lowmask,r3
        bis bitsleft,r3
        ash back,r4
        bic himask,r4
        mov r4,bitsleft
        mov #0o176640,r4
        br write
empty:  mov maskleft,r2
        mov bitsleft,r3
        clr maskleft
        clr bitsleft
write:  tst r2
        beq nopixel
        mov r1,(r4)
        mov r1,(r5)+
        mov 2(r4),(r5)+
        bic r2,2(r4)
        bis r3,2(r4)
nopixel:inc r1
        dec cols
        bgt pull
        blt endline
        mov maskleft,r2
        mov bitsleft,r3
        br write
endline:add step,r1
        cmp r1,cap
        bcs nextrow
        sub #12800,r1
nextrow:dec count
        bne newrow
        jmp saved
edge:   .word 0,0x0101,0x0303,0x0707,0x0f0f,0x1f1f,0x3f3f,0x7f7f

; Sky strokes in planes 1 and 2. The PPU uses only the optional blue fringe
; from mailbox 740,746,748. Counters continue at 25 Hz on a scrolling ring.
mtick=738
margcol=740
headx=742
bandbase=744
coolkind=746
coolx=748
mheight=750
sky:    clr coolkind
        mov skyframe,r2
        mov #35,margcol
        bit #128,r2
        beq firstsky
        clr margcol
firstsky:bic #0xff80,r2
        cmp r2,#42
        bge lone
        asl r2
        asl r2
        mov r2,mtick
        mov #280,mheight
        mov #1,coolkind
        mov #icywalk,r0
        mov #icytail+1,r1
        call meteor
        clr coolkind
        mov #238,mheight
        mov #twinwalk,r0
        mov #twintail+1,r1
        call meteor
        mov #1,coolkind
        jmp saved
lone:   cmp r2,#82
        blt yellow
        sub #82,r2
        asl r2
        asl r2
        mov r2,mtick
        mov #166,mheight
        mov #2,coolkind
        mov #longwalk,r0
        mov #longtail+1,r1
        call meteor
        jmp saved
yellow: sub #42,r2
        mov #35,r0
        sub margcol,r0
        mov r0,margcol
        mov #376,mheight
        cmp r2,#19
        bge scatter
        asl r2
        asl r2
        mov r2,mtick
        mov #flarewalk,r0
        mov #flaretail+1,r1
        call meteor
        jmp saved
scatter:sub #19,r2
        cmp r2,#16
        bge nofire
        asl r2
        mov fans(r2),r0
        mov #28,headx
        mov #7600,r1
        add skypos,r1
        cmp r1,#12800
        bcs faninside
        sub #12800,r1
faninside:add origin,r1
        add margcol,r1
        mov r1,bandbase
        call shape
nofire: jmp saved

meteor: add mtick,r0
        movb (r0)+,r3
        mov r3,headx
        movb (r0)+,r3
        add mheight,r3
        tst coolkind
        beq warmhead
        mov headx,coolx
warmhead:mul #20,r3
        add skypos,r3
        cmp r3,#12800
        bcs maingroup
        sub #12800,r3
maingroup:add margcol,r3
        add origin,r3
        mov r3,bandbase
        movb (r0)+,r2
        mov shapes(r2),-(sp)
        movb (r0),r2
        mov r1,r0
        call points
        mov (sp)+,r0
shape:  movb (r0)+,r2
points: tst r2
        beq mtdone
mtpoint:movb (r0)+,r3
        add headx,r3
        cmp r3,#80
        bcc mtnext
        movb (r0)+,r1
        bic #1,r1
        mov lrow(r1),r1
        add bandbase,r1
        add lcol(r3),r1
        cmp r1,cap
        bcs mtupper
        sub #12800,r1
mtupper:cmp r1,origin
        bcc mtready
        add #12800,r1
mtready:mov r1,(r4)
        mov r1,(r5)+
        mov 2(r4),r1
        mov r1,(r5)+
        bic lwhite(r3),r1
        bitb #1,-1(r0)
        beq mtput
        tst coolkind
        beq mtyellow
        bis lwhite(r3),r1
        br mtput
mtyellow:bis lgoldbit(r3),r1
mtput:  mov r1,2(r4)
        br mtend
mtnext: inc r0
mtend:  sob r2,mtpoint
mtdone: ret
