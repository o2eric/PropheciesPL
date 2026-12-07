exec(open('lxx.py',encoding='utf-8').read().split('chosen={}; report=[]')[0])
def rule(code,ch,v):
    if code=='Ps':
        c=psalm(ch,v)
        if ch==10: v+=21
        elif ch==115: v+=8
        elif ch==116 and v>9: v-=9
        elif ch==147 and v>11: v-=11
        return (code,c,v)
    if code=='Jr':
        if ch==33 and v>=14: return None   # brak w Septuagincie
        return (code,JER.get(ch,ch),v)
    if code=='Iz' and ch==8 and v==23: return (code,9,1)
    if code=='Iz' and ch==9: return (code,9,v+1)
    if code=='Jl' and ch==3: return (code,2,v+27)
    if code=='Mi' and ch==5: return (code,5,v+1)
    if code=='Ml' and ch==3 and v>=19: return (code,4,{19:1,20:2,21:3,22:6,23:4,24:5}[v])
    return (code,ch,v)
