"""On-screen UKNC keyboard guide. Codes are matrix scan codes in octal."""
from letters import shapes

# Distinguish the auxiliary keypad from the main row. Leave the firmware
# keys, VK, AR2 and the setup/reset shortcuts out of the assignment table.
names={
    0o116:'←', 0o133:'→', 0o154:'↑', 0o134:'↓', 0o113:'ПРОБЕЛ',
    0o46:'УПР', 0o66:'ГРАФ', 0o26:'ТАБ', 0o105:'СДВИГ',
    0o12:'К3', 0o14:'К4', 0o15:'К5',
}
for line,codes in [
    ('1234567890',[0o30,0o31,0o32,0o13,0o34,0o35,0o16,0o17,0o177,0o176]),
    ('ЙЦУКЕНГШЩЗХЪ',[0o27,0o50,0o51,0o52,0o33,0o54,0o55,0o36,0o37,0o157,0o156,0o155]),
    ('ФЫВАПРОЛДЖЭ',[0o47,0o70,0o71,0o72,0o53,0o74,0o75,0o56,0o57,0o137,0o136]),
    ('ЯЧСМИТЬБЮ',[0o67,0o110,0o111,0o112,0o73,0o114,0o115,0o76,0o77]),
]:
    assert len(line)==len(codes)
    names.update(zip(codes,line))
for n,code in enumerate((0o126,0o127,0o147,0o167,0o130,0o150,0o170,0o125,0o145,0o165)):
    names[code]='ДОП '+str(n)

headings=['↑↓ ВК    УСТ КЛАВИШИ','АР2 ОТМЕНА  К2 СБРОС','ВК ЗАДАТЬ АР2 ОТМЕНА']
defaults=['←  Ф  А','→  В  Д','↑  ПРОБЕЛ','АР2  П']
prompts=['НАЖМИТЕ','КОНФЛИКТ','НЕЛЬЗЯ']


def keyboard_data():
    font=bytearray(7)
    glyphs={}
    def text(s,width=10):
        assert len(s)<=width,s
        for c in s:
            if c in glyphs:continue
            glyphs[c]=len(font)//7
            font.extend(int(f'{v:05b}'[::-1],2)<<1 for v in bytes.fromhex(shapes[c]))
        return bytes(glyphs[c] for c in s)+bytes(1)
    # Offsets fit in one byte. Zero points at an empty name.
    offsets=bytearray(128)
    strings=bytearray(1)
    for scan,name in names.items():
        offsets[scan]=len(strings)
        strings.extend(text(name))
    assert len(strings)<=256
    parts={'keymap':bytes(offsets),'keynames':strings}
    for i,name in enumerate(defaults):parts['default'+str(i)]=text(name)
    for key,line in zip(('howto','binding','confirm'),headings):parts[key]=text(line,20)
    for key,line in zip(('askkey','conflict','reserved'),prompts):parts[key]=text(line)
    parts['keyfont']=font
    return {k:bytes(v)+bytes(len(v)%2) for k,v in parts.items()}


def guide(a,heading=0,rows=defaults):
    """UKNC's eight-pixel cells in video plane zero."""
    from letters import label
    for i,line in enumerate([headings[heading],*rows]):
        for n,ch in enumerate(line):
            label(a,ch,(81 if not i else 161)+8*n,245+9*(i-1) if i else 233)
