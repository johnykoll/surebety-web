# Generuje náhľadové obrázky článkov (1200x630) v štýle Terminál. Spustiť z koreňa repa: python tools/nahlady.py
# Obrázky sa potom nahrajú do WordPressu ako náhľadový obrázok (featured image) článku.
from PIL import Image, ImageDraw, ImageFont
import math
W,H=1200,630
BG=(11,15,20); GRID=(22,30,38); LINE=(34,46,58); TXT=(236,241,246); MUT=(140,155,170)
G=(34,197,94); GL=(74,222,128); CARD=(21,32,41); RED=(239,68,68)
F="/usr/share/fonts/opentype/inter/"
def f(name,s): return ImageFont.truetype(F+name,s)
HEAD=lambda s:f("InterDisplay-Bold.otf",s)
MONO=lambda s:ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",s)
BODY=lambda s:f("Inter-SemiBold.otf",s)

def base(kicker,lines):
    im=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(im)
    for x in range(0,W,40): d.line([(x,0),(x,H)],fill=GRID)
    for y in range(0,H,40): d.line([(0,y),(W,y)],fill=GRID)
    # logo
    d.rounded_rectangle([80,70,136,126],12,fill=G); d.text((108,98),"%",font=HEAD(34),fill=BG,anchor="mm")
    d.text((152,98),"surebety",font=HEAD(30),fill=TXT,anchor="lm")
    w=d.textlength("surebety",font=HEAD(30)); d.text((152+w,98),".blog",font=HEAD(30),fill=GL,anchor="lm")
    d.text((80,200),kicker,font=MONO(20),fill=GL)
    y=245
    for i,(t,c) in enumerate(lines):
        d.text((80,y),t,font=HEAD(58),fill=GL if c else TXT); y+=70
    d.rectangle([0,H-8,W,H],fill=G)
    d.text((80,H-50),"18+",font=MONO(18),fill=MUT,anchor="lm")
    return im,d

def pcard(d,x,y,rank,suit,red=False,w=120,h=170,rot=0):
    d.rounded_rectangle([x,y,x+w,y+h],12,fill=(236,241,246),outline=LINE,width=2)
    col=RED if red else BG
    d.text((x+14,y+10),rank,font=HEAD(34),fill=col)
    d.text((x+w/2,y+h/2+10),suit,font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",56),fill=col,anchor="mm")

def panel(d,x,y,w,h): d.rounded_rectangle([x,y,x+w,y+h],16,fill=CARD,outline=LINE,width=2)

def odds_rows(d,x,y,rows,hl=None,cols=("1","X","2")):
    for i,(name,vals) in enumerate(rows):
        yy=y+i*52
        if hl==i: d.rounded_rectangle([x-10,yy-8,x+330,yy+38],8,outline=G,width=2)
        d.text((x,yy),name,font=MONO(20),fill=TXT)
        for j,v in enumerate(vals):
            bx=x+150+j*62
            d.rounded_rectangle([bx,yy-4,bx+56,yy+30],6,fill=(30,44,56))
            d.text((bx+28,yy+13),v,font=MONO(18),fill=GL if (hl==i) else TXT,anchor="mm")

SANS=lambda s:ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",s)
out={}
# 1518 blackjack zakladna strategia
im,d=base("BLACKJACK · ZÁKLADNÁ STRATÉGIA",[("Blackjack:",0),("pravidlá a",0),("stratégia",1)])
panel(d,760,150,360,330)
pcard(d,800,190,"A","♠"); pcard(d,880,230,"K","♥",True)
d.text((1060,215),"21",font=HEAD(44),fill=GL,anchor="mm")
d.text((800,430),"výhoda kasína < 1 %",font=MONO(20),fill=GL)
out[1518]=im
# 1519 online blackjack
im,d=base("BLACKJACK · ONLINE",[("Online",0),("blackjack:",0),("RNG vs. live",1)])
panel(d,740,140,390,260); d.rectangle([760,160,1110,380],fill=(16,40,30))
d.ellipse([835,200,1035,400],outline=G,width=3)
pcard(d,860,230,"9","♦",True,90,128); pcard(d,935,250,"7","♣",False,90,128)
d.text((775,172),"● LIVE",font=MONO(18),fill=RED)
d.rectangle([900,400,970,430],fill=LINE); d.rectangle([860,430,1010,440],fill=LINE)
d.text((760,470),"RNG  |  live dealer",font=MONO(20),fill=GL)
out[1519]=im
# 1520 pocitanie kariet
im,d=base("BLACKJACK · POČÍTANIE KARIET",[("Počítanie",0),("kariet:",0),("Hi-Lo a true count",1)])
panel(d,770,150,350,340)
for i,(r,s,red,v,c) in enumerate([("5","♥",1,"+1",G),("8","♣",0," 0",MUT),("K","♠",0,"−1",RED)]):
    x=800+i*105; pcard(d,x,180,r,s,red,90,128); d.text((x+45,340),v,font=HEAD(40),fill=c,anchor="mm")
d.text((800,400),"running count  +4",font=MONO(20),fill=TXT)
d.text((800,436),"true count     +2",font=MONO(20),fill=GL)
out[1520]=im
# 1501 brokeri
im,d=base("BROKERI A KANCELÁRIE · 2026",[("Betting brokeri",0),("a kancelárie",0),("v roku 2026",1)])
panel(d,700,150,440,330)
d.text((730,175),"zápas          1     X     2",font=MONO(18),fill=MUT)
odds_rows(d,730,220,[("Pinnacle",("2.10","3.40","3.55")),("Sbobet",("2.08","3.45","3.60")),("Betfair",("2.12","3.40","3.50")),("3et",("2.11","3.35","3.60"))],hl=2)
d.text((730,440),"najlepší kurz na jednom mieste",font=MONO(17),fill=GL)
out[1501]=im
# 1601 betburger
im,d=base("SOFTVÉR · SUREBETY",[("BetBurger –",0),("moje skúsenosti",0),("so softvérom",1)])
cx,cy=940,320
for r in (60,110,160): d.ellipse([cx-r,cy-r,cx+r,cy+r],outline=LINE,width=2)
d.line([(cx-170,cy),(cx+170,cy)],fill=LINE,width=1); d.line([(cx,cy-170),(cx,cy+170)],fill=LINE,width=1)
d.pieslice([cx-160,cy-160,cx+160,cy+160],-60,-20,fill=(20,70,40))
d.line([(cx,cy),(cx+160*math.cos(math.radians(-20)),cy+160*math.sin(math.radians(-20)))],fill=G,width=3)
for (a,r,t) in [(-40,120,"2.4 %"),(130,80,"1.1 %"),(220,140,"0.8 %")]:
    px=cx+r*math.cos(math.radians(a)); py=cy+r*math.sin(math.radians(a))
    d.ellipse([px-8,py-8,px+8,py+8],fill=GL); d.text((px+14,py),t,font=MONO(18),fill=GL,anchor="lm")
out[1601]=im
# 1666 pyramida
im,d=base("VALUE BETTING · TIPSPORT PYRAMÍDA",[("Tipsport",0),("Pyramída:",0),("stratégia a šanca",1)])
for i in range(10):
    w=60+i*30; x=940-w/2; y=150+i*34
    c=G if i==0 else (30+i*3,60+i*8,48+i*4)
    d.rounded_rectangle([x,y,x+w,y+28],5,fill=c if i==0 else CARD,outline=G if i<1 else LINE,width=2)
    d.text((940,y+14),str(10-i),font=MONO(16),fill=BG if i==0 else MUT,anchor="mm")
d.text((940,520),"10 kôl · rastúce kurzy",font=MONO(18),fill=GL,anchor="mm")
out[1666]=im
# 1139 hendikepy
im,d=base("TYPY STÁVOK · ÁZIJSKÝ HENDIKEP",[("Čo sú",0),("hendikepy?",1)])
panel(d,740,160,380,300)
d.text((930,200),"AH",font=HEAD(40),fill=TXT,anchor="mm")
for i,(l,v) in enumerate([("−0.5","2.10"),("0","1.62"),("+0.5","1.33"),("+1.5","1.10")]):
    y=250+i*50; d.text((790,y),"AH(1) "+l,font=MONO(22),fill=TXT)
    d.rounded_rectangle([990,y-4,1080,y+30],6,fill=(30,44,56)); d.text((1035,y+13),v,font=MONO(20),fill=GL,anchor="mm")
out[1139]=im
# 1761 strategia podla hry (Cloudbet, Evolution, BetOnline)
im,d=base("BLACKJACK · STRATÉGIA PODĽA HRY",[("Rovnaká ruka,",0),("iné pravidlá,",0),("iný ťah",1)])
panel(d,690,150,450,330)
d.text((720,172),"11 proti 10",font=HEAD(34),fill=TXT)
for i,(n,t,c) in enumerate([("Cloudbet","DOUBLE",GL),("Evolution","ŤAHAŤ",RED),("BetOnline","DOUBLE",GL)]):
    y=240+i*76
    d.rounded_rectangle([720,y,1110,y+60],10,fill=(30,44,56))
    d.text((740,y+30),n,font=MONO(22),fill=TXT,anchor="lm"); d.text((1090,y+30),t,font=MONO(24),fill=c,anchor="rm")
out[1761]=im
for k,v in out.items(): v.save(f"assets/nahlady/nahlad-{k}.png",optimize=True)
# contact sheet
sheet=Image.new("RGB",(1200*2//2+20, (630//2+20)*4+20),(255,255,255))
ks=list(out)
sheet=Image.new("RGB",(2*600+30,(len(out)+1)//2*325+20),(250,250,250))
for i,k in enumerate(ks):
    t=out[k].resize((600,315)); sheet.paste(t,(10+(i%2)*610,10+(i//2)*325))
sheet.save("/tmp/nahlady-prehlad.png")
