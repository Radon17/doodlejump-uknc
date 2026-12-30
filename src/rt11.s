; RT-11 single-job executable. CPU section at byte 01000.
; The monitor has already loaded the whole file. No disk reads after entry.
saventry:
        mtps #0o340
        mov #0o1000,sp
        mov #0o176674,r4
        mov #pp,packet
        call send
        tstb pp
        bne failed
        clr 736
        mov #0o14000,pp
        call send
idle:   tst 736
        beq idle
        jmp worker
failed: mtps #0
        .word 0o104350          ; .EXIT if the resident firmware refuses loading
        br failed
send:   mov #packet,r1
        mov #5,r2
        br ready
put:    movb (r1)+,2(r4)
ready:  tstb (r4)
        bpl ready
        sob r2,put
        ret
packet: .word 0,0o177777
pp:     .word 0o10000,0o32,0o74000,stub,stubwords
; The firmware copies this code to PPU address 074000. Internal branches
; are relative. Reading a CPU word uses the plane ports, even under ROM.
; Park the display on a single all-black palette tag before any ROM
; display-list storage is reused for the game. It loops until the menu
; replaces the link at 0272. The tag is just beyond the status list.
holdtag=424
stub:   mtps #0o340
        clr 0o177066
        clr 0o177076
        clr 0o177700
        clr 0o177710
        clr 0o177130
        mov #holdtag,r1
        clr (r1)+
        clr (r1)+
        clr (r1)+
        mov r1,(r1)             ; holdtag+6 = four words, palette
        mov r1,0o272
        ; A 192-word dictionary occupies 448..831 until entry builds
        ; the real display list. The one live blank tag ends at 431.
        mov #1024,sp
        mov #packed,r0
        mov #448,r1
        mov #192,r3
        mov #0o177010,r4
        mov #0o177014,r5
dict:   mov r0,(r4)
        inc r0
        mov (r5),(r1)+
        sob r3,dict
        asl r0
        mov #start,r1
next:   call getbyte+0o74000-stub
        cmp r2,#192
        bcc coded
        asl r2
        mov 448(r2),(r1)+
        br next
coded:  cmp r2,#208
        bcc ref
        mov r2,r3
        sub #191,r3
literal:call getword+0o74000-stub
        mov r2,(r1)+
        sob r3,literal
        br next
ref:    cmp r2,#252
        bcs shortref
        bne done
        call getbyte+0o74000-stub
        mov r2,r3
        call getword+0o74000-stub
        br found
shortref:
        sub #208,r2
        mov r2,r3
        asr r3
        asr r3
        add #2,r3
        bic #0xfffc,r2
        swab r2
        mov r2,-(sp)
        call getbyte+0o74000-stub
        bis (sp)+,r2
        inc r2
found:  asl r2
        neg r2
        add r1,r2
repeat: mov (r2)+,(r1)+
        sob r3,repeat
        br next
done:   jmp start
getword:call getbyte+0o74000-stub
        mov r2,-(sp)
        call getbyte+0o74000-stub
        swab r2
        bis (sp)+,r2
        ret
; R0 counts physical bytes. MOV preserves the low bit shifted into C.
getbyte:mov r0,r2
        clc
        ror r2
        mov r2,(r4)
        mov (r5),r2
        bcc lower
        swab r2
lower:  bic #0xff00,r2
        inc r0
        ret
