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
        mov #0o14000,pp
        call send
idle:   wait
        br idle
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
stub:   mtps #0o340
        clr 0o177066
        clr 0o177076
        clr 0o177700
        clr 0o177710
        clr 0o177130
        mov #packed,r0
        mov #start,r1
        mov #0o177010,r4
        mov #0o177014,r5
next:   mov r0,(r4)
        inc r0
        mov (r5),r2
        beq done
        bmi repeat
literal:mov r0,(r4)
        inc r0
        mov (r5),(r1)+
        sob r2,literal
        br next
; A negative displacement is a byte offset within *low* PPU RAM.
repeat: add r1,r2
        mov r0,(r4)
        inc r0
        mov (r5),r3
backref:mov (r2)+,(r1)+
        sob r3,backref
        br next
done:   jmp start
