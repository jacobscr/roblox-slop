# Wie viele Fänge braucht ein Zeichenstein? Nur Chancen je Lebensraum, ohne Nacht, Spuren und Lampenstufe.
# "guided": der Spieler geht dorthin, wo die fehlende Art wohnt. "random": er wechselt planlos alle 5 Fänge.
import pathlib, random, re
s=open(pathlib.Path(__file__).parent.parent / 'src/shared/Config/Aliens.luau').read()
A={}
for b in re.split(r'\n\t\{\n',s)[1:]:
    i=re.search(r'id = "(\w+)"',b); h=re.search(r'habitats = \{(.*?)\}',b,re.S); r=re.search(r'rarity = "(\w+)"',b); t=re.search(r'site = "(\w+)"',b)
    if i and h and t and t[1]=='pompom_meadow': A[i[1]]=(r[1],{k:float(v) for k,v in re.findall(r'(\w+) = ([\d.]+)',h[1])})
    elif i and t and t[1]=='pompom_meadow': print('no habitats',i[1])
W=dict(common=60,uncommon=25,rare=10,epic=4,legendary=.9); O=list(W)
H=sorted({h for _,(r,hs) in A.items() for h in hs})
for h in H: print(h,{a:(r,hs[h]) for a,(r,hs) in A.items() if h in hs})
def pool(h):
    tiers={t:[(a,hs[h]) for a,(r,hs) in A.items() if r==t and h in hs] for t in O}
    w={t:0 for t in O}
    for k,t in enumerate(O):
        j=k
        while j>=0 and not tiers[O[j]]: j-=1
        if j<0: j=next(x for x in range(len(O)) if tiers[O[x]])
        w[O[j]]+=W[t]
    out=[]
    for t in O:
        tot=sum(x for _,x in tiers[t])
        out+=[(a,w[t]*x/tot) for a,x in tiers[t]]
    return out
P={h:pool(h) for h in H}
def run(targets,move,guided):
    got=set();n=0;h='meadow_grass' if 'meadow_grass' in H else H[0]
    while not targets<=got and n<20000:
        if n%move==0 and n>0:
            miss=sorted(targets-got)
            h=max(H,key=lambda x:dict(P[x]).get(miss[0],0)) if guided else random.choice(H)
        a,w=zip(*P[h]); got.add(random.choices(a,w)[0]); n+=1
    return n
random.seed(1)
S={'stone1 commons':{'tuftle','blibbo','wadlo'},'stone2 unc+rare':{'blumsy','lillop','hummbo'},'stone3 rare+epic':{'glubbin','noctulip','pearlo'},'all but legendary':{a for a in A if A[a][0]!='legendary'},'all 10':set(A)}
for k,t in S.items():
    for g in (False,True):
        r=sorted(run(t,5,g) for _ in range(600)); print(k,'guided' if g else 'random','median',r[300],'p90',r[540])
