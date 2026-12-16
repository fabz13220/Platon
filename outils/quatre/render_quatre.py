"""python3 render_quatre.py out.mp4 — « 4 jeux pour réveiller une soirée morte », vrais écrans BLIZ"""
import sys,os,wave,subprocess,tempfile,numpy as np
from playwright.sync_api import sync_playwright
D=os.path.dirname(os.path.abspath(__file__));P='/mnt/project-files/matiere-premiere/9x16/par-jeu/';FPS=30;SR=44100;out=sys.argv[1]
TMP=tempfile.mkdtemp()
G=[('1','L\'IMPOSTEUR',"Tout le monde a le même mot. Sauf un. Trouvez-le.",'11-l-imposteur',[(10.6,11.8),(13.2,14.6),(27.2,28.2),(29.2,30.6)]),
   ('2','SANS LE DIRE',"Fais deviner le mot sans dire les 5 interdits. Chrono.",'10-sans-le-dire',[(14.0,15.0),(18.0,19.0),(21.0,22.0),(24.0,25.2)]),
   ('3',"C'EST UNE 10 MAIS","Elle est parfaite, sauf un détail. Tu restes ou pas ?",'16-c-est-une-10-mais',[(13.0,14.4),(18.0,19.4),(25.5,26.9)]),
   ('4','LE CLASSEMENT',"Classe tes potes en secret. Les autres devinent la question.",'08-le-classement',[(11.2,12.6),(18.5,20.0),(28.3,29.8)])]
HOOK=1.6;END=3.2
tl=[];t=HOOK;fid=0
def extract(clip,a,b):
    global fid
    d=f'{TMP}/s{fid}';os.makedirs(d);fid+=1
    subprocess.run(['ffmpeg','-v','error','-ss',str(a),'-t',str(b-a),'-i',P+clip+'.mp4','-vf','fps=30,scale=870:-1','-q:v','3',d+'/%04d.jpg'],check=True)
    return d,len(os.listdir(d))
hookd,_=extract('01-accueil',0.3,0.4)
cuts=[]
for num,cap,rule,clip,segs in G:
    g0=t
    for a,b in segs:
        d,n=extract(clip,a,b);tl.append((t,t+n/FPS,d,num,cap,rule,g0));cuts.append(t);t+=n/FPS
total=t+END
def state(t):
    if t<HOOK:return {'src':f'file://{hookd}/0001.jpg','hook':1}
    for a,b,d,num,cap,rule,g0 in tl:
        if a<=t<b:
            k=min(int((t-a)*FPS)+1,len(os.listdir(d)));lt=t-g0
            return {'src':f'file://{d}/{k:04d}.jpg','num':num+' / 4','cap':cap,'rule':rule,'pop':1+0.08*max(0,1-lt/0.25)}
    return {'end':1}
buf=np.zeros(int((total+0.3)*SR),np.float32);rng=np.random.default_rng(3)
def mix(at,x):
    i=int(at*SR);j=min(len(buf),i+len(x));buf[i:j]+=x[:j-i]
def whoosh(d=0.22,amp=0.18):
    n=int(d*SR);x=np.convolve(rng.uniform(-1,1,n),np.ones(12)/12,'same');return amp*x*np.sin(np.linspace(0,np.pi,n))
def tone(f,d,amp,dec):
    tt=np.arange(int(d*SR))/SR;return amp*np.sin(2*np.pi*f*tt)*np.exp(-tt/dec)
for c in cuts:mix(c,whoosh())
for a,b,d,num,cap,rule,g0 in tl:
    if a==g0:mix(a,tone(660,0.4,0.35,0.12)+tone(990,0.4,0.2,0.1))
mix(0,tone(110,0.8,0.5,0.25));mix(t,tone(880,0.6,0.35,0.2)+tone(1320,0.6,0.2,0.15))
src=open('/home/claude/bliz/make_ad.py').read();mus=src[src.index('# musique douce'):src.index("with wave.open('/tmp/music.wav'")]
ns={'dur':total};exec('import numpy as np\n'+mus,ns);m=ns['a']/np.abs(ns['a']).max()*0.35;buf[:min(len(buf),len(m))]+=m[:len(buf)]
buf/=max(1,np.abs(buf).max()/0.95);wav=TMP+'/a.wav'
with wave.open(wav,'w') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((buf*32000).astype(np.int16).tobytes())
ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','image2pipe','-framerate',str(FPS),'-i','-','-i',wav,'-c:v','libx264','-preset','medium','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',out],stdin=subprocess.PIPE)
with sync_playwright() as p:
    br=p.chromium.launch(executable_path=os.environ.get('PW_EXE') or None,args=['--allow-file-access-from-files'])
    pg=br.new_page(viewport={'width':1080,'height':1920});pg.goto(f'file://{D}/quatre.html');pg.wait_for_timeout(500)
    for n in range(int(total*FPS)):
        pg.evaluate('s=>render(s)',state(n/FPS));ff.stdin.write(pg.screenshot(type='jpeg',quality=90))
    br.close()
ff.stdin.close();ff.wait();print(out,round(total,1),'s')
