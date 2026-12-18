import sys, json, math, os, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

F = "/usr/share/fonts/opentype/inter/"
def font(w, s): return ImageFont.truetype(F + {"b":"InterDisplay-Bold.otf","m":"InterDisplay-Medium.otf","x":"Inter-ExtraBold.otf"}.get(w, "InterDisplay-Bold.otf"), s)
NAVY1=(5,16,40); NAVY2=(10,42,92); NEON=(0,194,255); WHITE=(240,246,255); ALERT=(255,196,0)

def background(W,H):
    y = np.linspace(0,1,H)[:,None]; x=np.linspace(0,1,W)[None,:]
    t = np.clip(0.6*y+0.4*x,0,1)[...,None]
    arr = (np.array(NAVY1)*(1-t)+np.array(NAVY2)*t).astype(np.uint8)
    img = Image.fromarray(np.broadcast_to(arr,(H,W,3)).copy())
    # neon arcs, glow at quarter size
    g = Image.new("RGB",(W//4,H//4),(0,0,0)); d=ImageDraw.Draw(g)
    for i,r in enumerate([W*0.9, W*1.1, W*1.35]):
        r/=4; cx, cy = W/4*1.05, H/4*1.08
        d.arc([cx-r,cy-r,cx+r,cy+r],190,265,fill=NEON,width=2)
    g = g.filter(ImageFilter.GaussianBlur(3)).resize((W,H))
    lines = Image.new("RGB",(W,H)); d=ImageDraw.Draw(lines)
    for r in [W*0.9,W*1.1,W*1.35]:
        cx,cy=W*1.05,H*1.08; d.arc([cx-r,cy-r,cx+r,cy+r],190,265,fill=NEON,width=3)
    img = Image.fromarray(np.clip(np.asarray(img,dtype=np.int16)+np.asarray(g,dtype=np.int16)//2+np.asarray(lines,dtype=np.int16)//4,0,255).astype(np.uint8))
    # dot grid top-left
    d=ImageDraw.Draw(img)
    for i in range(6):
        for j in range(6): d.ellipse([W-200+i*26,40+j*26,W-196+i*26,44+j*26],fill=(40,90,160))
    return img

import re
WHATS="(48) 99164-3727"
# Regra fixa: nunca indicar contador ou outro profissional; o CTA é sempre falar com a IDR no WhatsApp.
WA_LINK="https://wa.me/5548991643727?text=Ol%C3%A1!%20Quero%20regularizar%20o%20meu%20neg%C3%B3cio."
CTA_TITLE="Regularize seu negócio com a IDR"
CTA_MSG="“Olá! Quero regularizar o meu negócio.”"
NOBREAK=[r"\(\d\d\) \d{4,5}-\d{4}", r"R\$ [\d.,]+( mil(hões|hão)?)?", r"\d+º de \w+", r"\d+ dias", r"\d+ (s|segundos|minutos?)\b"]
def protect(t):
    for p in NOBREAK: t=re.sub(p, lambda m:m.group(0).replace(" ","\u00a0"), t)
    return t
EMOJI_FONT="/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
def emoji(ch, size):
    f=ImageFont.truetype(EMOJI_FONT,109); im=Image.new("RGBA",(160,160),(0,0,0,0))
    ImageDraw.Draw(im).text((10,10),ch,font=f,embedded_color=True)
    im=im.crop(im.getbbox()); r=size/max(im.size); return im.resize((int(im.width*r),int(im.height*r)),Image.LANCZOS)
LOGO=Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"logo-idr.png")).convert("RGBA")
def wrap(text, fnt, maxw, draw):
    words=protect(text).split(" "); lines=[]; cur=""
    for w in words:
        t=(cur+" "+w).strip()
        if draw.textlength(t,font=fnt)<=maxw: cur=t
        else: lines.append(cur); cur=w
    if cur: lines.append(cur)
    return lines

def text_block(draw, text, x, y, maxw, size, fill, weight="b", spacing=1.18, hl=None):
    f=font(weight,size); lines=wrap(text,f,maxw,draw)
    for ln in lines:
        draw.text((x,y),ln.replace("\u00a0"," "),font=f,fill=fill); y+=int(size*spacing)
    return y

def brand(draw,W,H,top,bottom,left,label=None):
    lg=LOGO.resize((84,84),Image.LANCZOS); draw._image.paste(lg,(left,top-14),lg)
    draw.text((left+100,top+2),"IDR",font=font("x",44),fill=WHITE)
    draw.text((left+100+draw.textlength("IDR ",font=font("x",44)),top+14),"TECNOLOGIA",font=font("m",26),fill=NEON)
    if label: draw.text((left,bottom-40),label,font=font("m",28),fill=(150,180,220))

def slide(post, i, n, W=1080, H=1350):
    s=post["slides"][i]; img=background(W,H); d=ImageDraw.Draw(img); M=90
    brand(d,W,H,M,H-M,M,"idr.tec.br")
    d.text((W-M-d.textlength(f"{i+1}/{n}",font=font("m",28)),H-M-40),f"{i+1}/{n}",font=font("m",28),fill=(150,180,220))
    if i==0:
        d.rounded_rectangle([M,330,M+56+d.textlength(post["tag"],font=font("b",30)),384],radius=27,fill=ALERT); d.text((M+28,338),post["tag"],font=font("b",30),fill=NAVY1)
        y=text_block(d,s,M,440,W-2*M,92,WHITE,"x",1.12)
        if post.get("cover_emoji"): e=emoji(post["cover_emoji"],130); img.paste(e,(M,y+40),e)
        d.text((M,H-M-120),"Arraste para o lado  →",font=font("m",34),fill=NEON)
    elif i==n-1:
        y=text_block(d,CTA_TITLE,M,300,W-2*M,84,WHITE,"x",1.12)
        y+=50; d.rounded_rectangle([M,y,W-M,y+120],radius=60,fill=NEON)
        t="WhatsApp "+WHATS; f=font("x",50); e=emoji("📲",56); tw=d.textlength(t,font=f)+72
        x0=(W-tw)/2; img.paste(e,(int(x0),y+30),e); d.text((x0+72,y+30),t,font=f,fill=NAVY1)
        y+=180; d.text((M,y),"Toque no link da bio e envie:",font=font("m",40),fill=(180,205,240))
        y+=70; f=font("b",44); bw=W-2*M; lines=wrap(CTA_MSG,f,bw-80,d); bh=len(lines)*58+60
        d.rounded_rectangle([M,y,M+bw,y+bh],radius=34,fill=(37,211,102))
        yy=y+30
        for ln in lines: d.text((M+40,yy),ln.replace("\u00a0"," "),font=f,fill=NAVY1); yy+=58
        y+=bh+60; e=emoji("🌐",44); img.paste(e,(M,y),e); d.text((M+62,y),"idr.tec.br",font=font("b",44),fill=WHITE)
    else:
        ic=post.get("icons",[None]*n)[i]
        if ic: e=emoji(ic,130); img.paste(e,(M,340),e)
        else: d.text((M,330),f"{i:02d}",font=font("x",140),fill=NEON)
        text_block(d,s,M,520,W-2*M,70,WHITE,"b",1.2)
    return img

def music(path, secs, style):
    sr=44100; t=np.arange(int(sr*secs))/sr
    roots={"tensao":[57,53,55,52],"corporativo":[60,57,53,55],"lofi":[57,62,55,60],"neutro":[60,55,57,53]}[style]
    bpm={"tensao":100,"corporativo":112,"lofi":80,"neutro":96}[style]; beat=60/bpm; bar=beat*4
    out=np.zeros_like(t)
    hz=lambda m:440*2**((m-69)/12)
    for k,r in enumerate(roots*20):
        st=k*bar*2
        if st>=secs: break
        idx=(t>=st)&(t<st+bar*2); tt=t[idx]-st
        env=np.minimum(1,tt/0.4)*np.minimum(1,(bar*2-tt)/0.4)
        for m in ([r,r+3,r+7] if style=="tensao" else [r,r+4,r+7,r+11]):
            out[idx]+=0.06*env*(np.sin(2*np.pi*hz(m)*tt)+0.3*np.sin(2*np.pi*hz(m)*2*tt+0.5))
        out[idx]+=0.08*env*np.sin(2*np.pi*hz(r-24)*tt)
    nb=int(secs/beat)+1
    for b in range(nb):
        st=b*beat; idx=(t>=st)&(t<st+0.25); tt=t[idx]-st
        out[idx]+=0.35*np.exp(-tt*18)*np.sin(2*np.pi*(55+90*np.exp(-tt*30))*tt)  # kick
        st2=st+beat/2; idx=(t>=st2)&(t<st2+0.06); tt=t[idx]-st2
        out[idx]+=0.05*np.exp(-tt*60)*np.random.randn(idx.sum())  # hat
    fade=np.minimum(1,np.minimum(t/1.0,(secs-t)/1.5)); out*=fade
    out=out/np.max(np.abs(out))*0.8
    import wave
    with wave.open(path,"wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((out*32767).astype(np.int16).tobytes())

def video(post, outdir):
    W,H=1080,1920; L,R,T,B=60,140,150,450  # safe zone
    bg=background(W,H); scenes=post["tiktok"]; per=post.get("scene_secs",3.2)
    secs=per*len(scenes)+1.0; fps=30
    fr="/tmp/idr_frames"; os.makedirs(fr,exist_ok=True)
    layers=[]
    for sc in scenes:
        lay=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(lay)
        y=700 if not sc.get("big") else 640
        if sc.get("cta"): sc=dict(sc,kicker="REGULARIZE COM A IDR",text="WhatsApp "+WHATS)
        if sc.get("kicker"): d.text((L+30,y-110),sc["kicker"],font=font("b",56),fill=ALERT); 
        if sc.get("emoji"): e=emoji(sc["emoji"],120); lay.paste(e,(L+30,y-(260 if sc.get("kicker") else 150)),e)
        size=sc.get("size",84)
        yb=text_block(d,sc["text"],L+30,y,W-L-R-60,size,WHITE if not sc.get("cta") else NEON,"x",1.15)
        if sc.get("cta"):
            yb+=40; d.text((L+30,yb),"Toque no link da bio e mande:",font=font("m",48),fill=WHITE)
            text_block(d,CTA_MSG,L+30,yb+80,W-L-R-60,54,(37,211,102),"b",1.2)
        layers.append(lay)
    base=bg.copy(); d=ImageDraw.Draw(base); brand(d,W,H,T+30,H-B,L+30)
    d.text((L+30,H-B-70),"idr.tec.br",font=font("m",36),fill=(150,180,220))
    N=int(secs*fps)
    for f in range(N):
        tsec=f/fps; k=min(int(tsec//per),len(scenes)-1); lt=tsec-k*per
        a=min(1,lt/0.35); 
        if k<len(scenes)-1: a=min(a,max(0,(per-lt)/0.25))
        dy=int((1-min(1,lt/0.35))**2*80)
        fr_img=base.copy()
        lay=layers[k]
        if a<1: 
            al=lay.getchannel("A").point(lambda v:int(v*a)); lay=lay.copy(); lay.putalpha(al)
        fr_img.paste(lay,(0,dy),lay)
        # progress bar inside safe area
        ImageDraw.Draw(fr_img).rectangle([L+30,H-B-10,L+30+int((W-L-R-60)*tsec/secs),H-B-4],fill=NEON)
        fr_img.save(os.path.join(fr,f"{f:05d}.jpg"),quality=90)
    import trilha  # trilha variada por post (gênero em rodízio diário); "trilha": "<gênero>" no JSON força um estilo
    wav="/tmp/idr_trilha.wav"; print("trilha:",trilha.compor(wav,secs,post.get("music","neutro"),trilha.semente_do_post(post,outdir),post.get("trilha")))
    subprocess.run(["ffmpeg","-y","-loglevel","error","-framerate",str(fps),"-i",os.path.join(fr,"%05d.jpg"),"-i",wav,"-c:v","libx264","-pix_fmt","yuv420p","-preset","medium","-crf","20","-c:a","aac","-b:a","160k","-shortest",os.path.join(outdir,"tiktok.mp4")],check=True)
    subprocess.run(["rm","-rf",fr])

if __name__=="__main__":
    post=json.load(open(sys.argv[1])); out=sys.argv[2]; os.makedirs(out,exist_ok=True)
    n=len(post["slides"])
    for i in range(n): slide(post,i,n).save(os.path.join(out,f"slide{i+1}.png"))
    if len(sys.argv)<4: video(post,out)
