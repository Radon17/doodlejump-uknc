; UKNC disk boot. The ROM passes the drive number in R0.
        nop
        br boot
        .org 0o40
boot:   mtps #0o340
        mov #508,sp
        bic #0xfffc,r0
        movb r0,unit
        mov #0o176674,r4
        mov #disk,packet
        mov #0o4000,disk
        mov #payload,dest+2
        call send
        tstb disk
        bne err
        mov #pp,packet
        call send
        tstb pp
        bne err
        mov #0o14000,pp
        call send
idle:   wait
        br idle
err:    br err
send:   mov #packet,r1
        mov #5,r2
        br ready
put:    movb (r1)+,2(r4)
ready:  tstb (r4)
        bpl ready
        sob r2,put
        ret
packet: .word 0,0o177777
disk:   .word 0o4000
device: .word 2
unit = device+1
track:  .word 512
sector = track+1
dest:   .word 512,256
pp:     .word 0o10000,0o32,0o74000,stub,stubwords
stub:   mtps #0o340
        clr 0o177066
        clr 0o177076
        clr 0o177700
        clr 0o177710
        clr 0o177130
        mov #256,r0
        mov #start,r1
        mov #words,r2
copy:   mov r0,0o177010
        mov 0o177014,(r1)+
        inc r0
        sob r2,copy
        jmp start
