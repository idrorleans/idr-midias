"""Artes da IDR com fotos (carrossel + vídeo), em 4 modelos visuais. Uso:
    python3 tools/render_foto.py tools/AAAA-MM-DD.json AAAA-MM-DD [--so-slides|--so-video]

Campos do JSON, além dos de sempre (tag, slides, tiktok, music, trilha):
  "modelo": cinema | revista | bloco | cartao   (sem o campo: rodízio pela data)
  "fotos": uma por slide      "fotos_video": uma por cena
     cada foto = id do Pexels, ou {"id": 123, "pos": "50% 30%"} para escolher o enquadramento
  *palavra* nos textos = destaque na cor do modelo.
As fotos são baixadas para tools/fotos/ (fora do git). Música: trilha.py.
"""
import sys, os, re, json, html, subprocess, tempfile, urllib.request, zlib, datetime
AQUI=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,AQUI)
NAVY="#051028"; NAVY2="#0a2a5c"; NEON="#00c2ff"; BRANCO="#f0f6ff"; AMAR="#ffc400"
MODELOS=["cinema","revista","bloco","cartao"]
WHATS="(48) 99164-3727"; CTA="Regularize seu negócio com a *IDR*"
FPS=30

def foto(f):
    f=f if isinstance(f,dict) else {"id":f}
    d=os.path.join(AQUI,"fotos"); os.makedirs(d,exist_ok=True); p=os.path.join(d,f"{f['id']}.jpg")
    if not os.path.exists(p):
        u=f"https://images.pexels.com/photos/{f['id']}/pexels-photo-{f['id']}.jpeg?auto=compress&cs=tinysrgb&h=2200"
        r=urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"})
        dados=urllib.request.urlopen(r,timeout=60).read(); open(p,"wb").write(dados)
    return p,f.get("pos","50% 40%")

JUNTO=[r"\(\d\d\) \d{4,5}-\d{4}",r"R\$ [\d.,]+( mil(hões|hão)?)?",r"\d+º de \w+",r"\d+ (dias|segundos|minutos?)\b",r"NF[CS]?-e",r"\S+ →",r"\b[OAE] \w+"]
def txt(t):
    t=html.escape(t,quote=False)
    t=re.sub("|".join(f"(?:{p})" for p in JUNTO),lambda m:f"<span class=nb>{m.group(0)}</span>",t)
    return re.sub(r"\*(.+?)\*",r"<b>\1</b>",t)

CSS=f"""*{{box-sizing:border-box;margin:0}}html,body{{background:transparent;overflow:hidden;font-family:'Inter Display','Inter',sans-serif}}
.a{{position:absolute}}.nb{{white-space:nowrap}}.ft{{background-size:cover}}.box{{position:absolute;display:flex;flex-direction:column;overflow:visible}}.box>*{{flex:none}}
.fit{{font-weight:800;line-height:1.13;letter-spacing:-.018em;text-wrap:balance}}.fit b{{font-weight:800}}
.tag{{display:inline-block;align-self:flex-start;font-weight:700;font-size:30px;letter-spacing:.04em;padding:12px 26px;margin-bottom:30px;white-space:nowrap}}
.wa{{display:flex;align-items:center;justify-content:center;gap:18px;border-radius:60px;height:116px;font-weight:800;font-size:47px;white-space:nowrap;margin-top:44px;flex:none}}
.hint{{font-size:38px;font-weight:500;margin-top:30px}}.site{{font-size:38px;font-weight:700;margin-top:18px}}"""

def layout(modelo,tipo,i,W,H,video):
    """tipo: capa|meio|cta. Devolve retângulo da foto, painel (html), caixa de texto, cores e canto da marca."""
    L,R,T,B=(80,160,170,470) if video else (84,84,84,84)
    o=dict(foto=(0,0,W,H),painel="",cor=BRANCO,hl=NEON,marca=(L,T),marca_cor=BRANCO,max=(104 if video else 92) if tipo=="capa" else (88 if video else 74),just="flex-end",tagbg=AMAR,tagcor=NAVY,tagr=30)
    def cx(x,y,x2,y2): o["box"]=(x,y,x2-x,y2-y)
    pe=H-B-(0 if video else 70)   # fim do texto; no carrossel sobra lugar para o rodapé
    k=i%3 if tipo=="meio" else (0 if tipo=="capa" else 1)
    escuro=f"<div class=a style='inset:0;background:linear-gradient(180deg,{NAVY}d0 0%,{NAVY}22 24%,{NAVY}33 42%,{NAVY}ee 72%,{NAVY} 100%)'></div>"
    if modelo=="cinema":
        if tipo!="meio" or k!=2 or video:
            o["painel"]=escuro+f"<div class=a style='left:0;bottom:0;width:{W}px;height:14px;background:{NEON}'></div>"; cx(L,int(H*.34),W-R,pe)
        else:   # respiro em ciano com foto redonda
            o["foto"]=(W-620,-90,720,720); o["redonda"]=True
            o["fundo"]=NEON; o["cor"]=NAVY; o["hl"]="marca"; o["marca_cor"]=NAVY; cx(L,660,W-R,pe)
    elif modelo=="revista":
        ph=int(H*((.42 if tipo=='cta' else .52) if video else .50)); o.update(fundo="#f4f8fd",cor=NAVY,hl="#0080d6",tagbg=NAVY,tagcor=BRANCO,tagr=0,just="flex-start")
        if k==1 and not video and tipo=="meio":   # foto embaixo
            o["foto"]=(L,H-ph-70,W-L,ph+70); o["marca_cor"]=NAVY; cx(L,T+130,W-R,H-ph-110); o["just"]="center"; o["rodape"]=False
        else:
            o["foto"]=(0,0,W-(0 if k==0 else L),ph)
            o["painel"]=f"<div class=a style='left:0;top:0;width:{o['foto'][2]}px;height:{ph}px;background:linear-gradient(180deg,{NAVY}e0,transparent 46%)'></div><div class=a style='left:{L}px;top:{ph-9}px;width:220px;height:18px;background:{NEON}'></div>"
            cx(L,ph+56,W-R,pe)
    elif modelo=="bloco":
        ph=int(H*(.50 if video else .58)); ciano=(k!=2); inv=(i%2==1)
        fundo=NEON if ciano else NAVY2; o.update(fundo=fundo,foto=(0,0,W,ph),cor=NAVY if ciano else BRANCO,hl="marca" if ciano else NEON,tagbg=NAVY if ciano else AMAR,tagcor=BRANCO if ciano else NAVY,tagr=8,just="center")
        a,b=(ph-150,ph-10) if not inv else (ph-10,ph-150)
        o["painel"]=f"<div class=a style='inset:0;background:linear-gradient(180deg,{NAVY}c0,transparent 24%)'></div><svg class=a style='inset:0' width={W} height={H}><polygon points='0,{a-34} {W},{b-34} {W},{b+60} 0,{a+60}' fill='{AMAR if not ciano else NAVY}'/><polygon points='0,{a} {W},{b} {W},{H} 0,{H}' fill='{fundo}'/></svg>"
        cx(L,ph+14,W-R,pe)
    else:  # cartao
        alto=(k==1 and not video and tipo=="meio")
        o.update(cor=NAVY,hl="#0080d6",max=84 if tipo=="capa" else 66,cartao=True,just="flex-start" if alto else "flex-end",tagbg=NEON)
        o["painel"]=f"<div class=a style='inset:0;background:linear-gradient(180deg,{NAVY}d8 0%,{NAVY}30 26%,{NAVY}30 60%,{NAVY}cc 100%)'></div>"
        cx(L-24,T+120 if alto else int(H*.36),W-R+24,pe)
    o["lr"]=(L,R,T,B); return o

def marca(x,y,cor):
    return f"<div class=a style='left:{x}px;top:{y}px;display:flex;align-items:center;gap:16px;color:{cor}'><img src='file://{AQUI}/logo-idr.png' width=76 height=76><span style='font-weight:800;font-size:42px'>IDR</span><span style='font-weight:500;font-size:25px;padding-top:9px;letter-spacing:.03em'>TECNOLOGIA</span></div>"

def peca(modelo,tipo,i,n,texto,tag,f,W,H,video,camada="tudo",tam=None):
    o=layout(modelo,tipo,i,W,H,video); L,R,T,B=o["lr"]; p,pos=foto(f); x,y,w,h=o["foto"]
    ft=f"<div class='a ft' style=\"left:{x}px;top:{y}px;width:{w}px;height:{h}px;background-image:url('file://{p}');background-position:{pos};{'border-radius:50%;border:16px solid '+NAVY if o.get('redonda') else ''}\"></div>"
    fundo=f"<div class=a style='inset:0;background:{o['fundo']}'></div>" if o.get("fundo") else ""
    if camada=="chrome" and fundo:  # recorte transparente onde a foto passa no vídeo
        fundo=f"<div class=a style='left:0;right:0;top:{y+h}px;bottom:0;background:{o['fundo']}'></div>"
        if w<W: fundo+=f"<div class=a style='left:{w}px;right:0;top:0;bottom:0;background:{o['fundo']}'></div>"
    escuro_rod=o["cor"]==BRANCO or o.get("cartao"); cr="#a9c4e8" if escuro_rod else NAVY+"b0"
    rod="" if video or o.get("rodape") is False else f"<div class=a style='left:{L}px;right:{R}px;bottom:{B-34}px;display:flex;justify-content:space-between;font-size:27px;font-weight:500;color:{cr}'><span>idr.tec.br</span><span>{'Arraste para o lado →' if tipo=='capa' else f'{i+1}/{n}'}</span></div>"
    chrome=o["painel"]+marca(*o["marca"],o["marca_cor"])+rod
    tg=f"<div class=tag style='background:{o['tagbg']};color:{o['tagcor']};border-radius:{o['tagr']}px'>{html.escape(tag)}</div>" if tag and tipo!="cta" else ""
    corpo=f"<div class=fit data-max={tam or o['max']}>{txt(CTA if tipo=='cta' else texto)}</div>"
    if tipo=="cta":
        inv=o["cor"]==NAVY; bw,cw=(NAVY,BRANCO) if inv else (NEON,NAVY)
        corpo+=f"<div class=wa style='background:{bw};color:{cw}'><svg width=50 height=50 viewBox='0 0 24 24' fill='{cw}'><path d='M12 2a10 10 0 0 0-8.6 15L2 22l5.1-1.3A10 10 0 1 0 12 2zm5.3 13.9c-.2.6-1.3 1.2-1.8 1.2-.5.1-1 .2-3.2-.7-2.7-1.1-4.4-3.8-4.5-4-.1-.2-1.1-1.4-1.1-2.7s.7-1.9.9-2.2c.2-.3.5-.3.7-.3h.5c.2 0 .4 0 .6.5l.8 1.9c.1.2 0 .4-.1.5l-.6.8c-.1.2-.3.3-.1.6.2.3.8 1.3 1.7 2.1 1.1 1 2.1 1.3 2.4 1.5.3.1.5.1.6-.1l.9-1.1c.2-.3.4-.2.6-.1l1.9.9c.3.1.5.2.5.3.1.2.1.7-.2 1.3z'/></svg>{WHATS}</div><div class=hint>Toque no link da bio e fale com a gente</div>"+("" if rod else "<div class=site>idr.tec.br</div>")
    bx,by,bw_,bh=o["box"]
    if o.get("cartao"): corpo=f"<div style='background:#fff;border-radius:36px;padding:52px 50px 54px;border-bottom:14px solid {NEON};display:flex;flex-direction:column'>{tg}{corpo}</div>"; tg=""
    t=f"<div class=box style='left:{bx}px;top:{by}px;width:{bw_}px;height:{bh}px;justify-content:{o['just']};color:{o['cor']}'>{tg}{corpo}</div>"
    dentro={"tudo":fundo+ft+chrome+t,"chrome":fundo+chrome,"texto":t}[camada]
    return f"<!doctype html><meta charset=utf-8><style>{CSS}.fit b{{{'background:linear-gradient(transparent 14%,#fff 14%,#fff 93%,transparent 93%);padding:0 .1em;box-decoration-break:clone;-webkit-box-decoration-break:clone;line-height:1' if o['hl']=='marca' else 'color:'+o['hl']}}}</style><body style='width:{W}px;height:{H}px;position:relative'>{dentro}</body>",o,p,pos

def fotografar(jobs,tmp):
    l=[]
    for k,(h,png,W,H,tr) in enumerate(jobs):
        a=f"{tmp}/p{k}.html"; open(a,"w").write(h); l.append(dict(html=a,png=os.path.abspath(png),w=W,h=H,transparente=tr))
    open(f"{tmp}/l.json","w").write(json.dumps(l)); r=subprocess.run(["node",f"{AQUI}/shots.js",f"{tmp}/l.json"],capture_output=True,text=True)
    print(r.stdout,end="")
    if r.returncode or '"ok":false' in r.stdout: raise SystemExit("texto não coube ou falhou:\n"+r.stderr)

def slides(post,modelo,out,tmp):
    S=post["slides"]; n=len(S); jobs=[]; assert len(post["fotos"])==n,"fotos: uma por slide"
    for i,s in enumerate(S):
        tipo="capa" if i==0 else "cta" if i==n-1 else "meio"
        h,*_=peca(modelo,tipo,i,n,s,post["tag"] if i==0 else None,post["fotos"][i],1080,1350,False); jobs.append((h,f"{out}/slide{i+1}.png",1080,1350,False))
    fotografar(jobs,tmp)

def video(post,modelo,out,tmp):
    from PIL import Image, ImageOps
    W,H=1080,1920; C=post["tiktok"]; n=len(C); per=post.get("scene_secs",3.4); X=.3; jobs=[]; info=[]
    assert len(post["fotos_video"])==n,"fotos_video: uma por cena"
    for i,c in enumerate(C):
        tipo="capa" if i==0 else "cta" if c.get("cta") else "meio"
        for cam in ("chrome","texto"):
            h,o,p,pos=peca(modelo,tipo,i,n,c.get("text",""),c.get("kicker"),post["fotos_video"][i],W,H,True,cam); jobs.append((h,f"{tmp}/{cam}{i}.png",W,H,True))
        x,y,w,hh=o["foto"]; px,py=[float(v.strip("%"))/100 for v in pos.split()]
        ImageOps.fit(Image.open(p).convert("RGB"),(w*2,hh*2),Image.LANCZOS,centering=(px,py)).save(f"{tmp}/f{i}.jpg",quality=93); info.append((x,y,w,hh))
    fotografar(jobs,tmp)
    for i,(x,y,w,hh) in enumerate(info):   # cada cena: foto com zoom lento + painel + texto entrando
        d=per+(1.2 if i==n-1 else X); q=int(d*FPS); z=f"1+0.09*on/{q}" if i%2==0 else f"1.09-0.09*on/{q}"
        ent="" if i==0 else ",fade=t=in:st=0.15:d=0.35:alpha=1"; dy="0" if i==0 else "if(lt(t,0.5),70*pow(1-t/0.5,2),0)"
        fc=(f"[0]zoompan=z='{z}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':d={q}:s={w}x{hh}:fps={FPS}[f];color=c=black:s={W}x{H}:r={FPS}:d={d}[k];"
            f"[k][f]overlay={x}:{y}[a];[a][1]overlay=0:0[b];[2]format=rgba{ent}[t];[b][t]overlay=0:'{dy}',format=yuv420p[v]")
        subprocess.run(["ffmpeg","-y","-loglevel","error","-i",f"{tmp}/f{i}.jpg","-loop","1","-framerate",str(FPS),"-i",f"{tmp}/chrome{i}.png","-loop","1","-framerate",str(FPS),"-i",f"{tmp}/texto{i}.png","-filter_complex",fc,"-map","[v]","-t",str(d),"-c:v","libx264","-preset","veryfast","-crf","14",f"{tmp}/c{i}.mp4"],check=True)
    secs=per*n+1.2; import trilha
    print("trilha:",trilha.compor(f"{tmp}/m.wav",secs,post.get("music","neutro"),trilha.semente_do_post(post,out),post.get("trilha")))
    tr={"cinema":"fade","revista":"slideleft","bloco":"wipeup","cartao":"smoothleft"}[modelo]; fc=""; ant="0"
    for i in range(1,n): fc+=f"[{ant}][{i}]xfade=transition={tr}:duration={X}:offset={per*i:.3f}[x{i}];"; ant=f"x{i}"
    fc+=f"[{ant}]null[v]"
    subprocess.run(["ffmpeg","-y","-loglevel","error"]+sum([["-i",f"{tmp}/c{i}.mp4"] for i in range(n)],[])+["-i",f"{tmp}/m.wav","-filter_complex",fc,"-map","[v]","-map",f"{n}:a","-c:v","libx264","-pix_fmt","yuv420p","-preset","medium","-crf","21","-c:a","aac","-b:a","160k","-shortest","-movflags","+faststart",f"{out}/tiktok.mp4"],check=True)

if __name__=="__main__":
    post=json.load(open(sys.argv[1])); out=sys.argv[2].rstrip("/"); os.makedirs(out,exist_ok=True)
    try: dia=datetime.date.fromisoformat(os.path.basename(out)).toordinal()
    except ValueError: dia=zlib.crc32(out.encode())
    modelo=post.get("modelo") or MODELOS[dia%4]; print("modelo:",modelo)
    with tempfile.TemporaryDirectory() as tmp:
        if post["slides"] and "--so-video" not in sys.argv: slides(post,modelo,out,tmp)
        if "--so-slides" not in sys.argv: video(post,modelo,out,tmp)
