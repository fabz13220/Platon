"""python3 render_duel.py out.mp4 — défi « mets pause au vert » sur les vrais écrans de Duel réflexe"""
import sys,os,wave,subprocess,tempfile,numpy as np
from playwright.sync_api import sync_playwright
D=os.path.dirname(os.path.abspath(__file__));FPS=30;SR=44100;out=sys.argv[1]
A=f'file://{D}/f_6.8.png';A2=f'file://{D}/f_7.3.png';G=f'file://{D}/f_8.5.png';R=f'file://{D}/f_10.5.png';M=f'file://{D}/f_0.5.png'
# (début, fin, type, données)
T=[(0,2.4,'intro',{}),(2.4,4.7,'wait',{'round':'1 / 3'}),(4.7,6.1,'green',{'round':'1 / 3'}),
   (6.1,6.6,'ready',{'round':'2 / 3'}),(6.6,7.3,'wait',{'round':'2 / 3'}),(7.3,8.7,'green',{'round':'2 / 3'}),
   (8.7,9.4,'ready',{'round':'3 / 3','cap':'LA 3E, *LA PLUS DURE*'}),(9.4,13.4,'wait',{'round':'3 / 3','cap':'LA 3E, *LA PLUS DURE*'}),(13.4,14.8,'green',{'round':'3 / 3'}),
   (14.8,17.5,'end',{})]
total=T[-1][1]
def rate(ms):
    return '🔥 Réflexes de chat' if ms<250 else 'Pas mal du tout' if ms<400 else 'Bof…' if ms<600 else "T'as dormi ?"
def state(t):
    a,b,k,d=next(x for x in T if x[0]<=t<x[1]) if t<total else T[-1]
    if k=='intro':return {'bg':A,'cap':"METS PAUSE DÈS QUE C'EST *VERT*",'sub':'Le chiffre = ton temps de réaction'}
    if k=='wait':return {'bg':A if int(t*2.5)%2==0 else A2,**d}
    if k=='ready':return {'bg':R,**d}
    if k=='green':
        ms=int((t-a)*1000)//10*10;return {'bg':G,'round':d['round'],'ms':f'{ms} ms','rate':rate(ms)}
    return {'bg':M,'dim':0.72,'cap':"T'AS EU COMBIEN ? *DIS-LE* 👇",'tag':1}
# son : tic pendant l'attente, ding au vert, musique douce basse
buf=np.zeros(int((total+0.3)*SR),np.float32)
def mix(at,x):
    i=int(at*SR);j=min(len(buf),i+len(x));buf[i:j]+=x[:j-i]
def tone(f,d,amp,dec):
    t=np.arange(int(d*SR))/SR;return amp*np.sin(2*np.pi*f*t)*np.exp(-t/dec)
for a,b,k,d in T:
    if k=='wait':
        x=a
        while x<b-0.05:mix(x,tone(1800,0.04,0.25,0.01));x+=0.5
    if k=='green':mix(a,tone(1320,0.5,0.5,0.15)+tone(1980,0.5,0.25,0.1))
    if k=='end':mix(a,tone(110,0.6,0.6,0.2))
src=open('/home/claude/bliz/make_ad.py').read();mus=src[src.index('# musique douce'):src.index("with wave.open('/tmp/music.wav'")]
ns={'dur':total};exec('import numpy as np\n'+mus,ns);m=ns['a']/np.abs(ns['a']).max()*0.12;buf[:min(len(buf),len(m))]+=m[:len(buf)]
buf/=max(1,np.abs(buf).max()/0.95);wav=tempfile.mktemp(suffix='.wav')
with wave.open(wav,'w') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((buf*32000).astype(np.int16).tobytes())
ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','image2pipe','-framerate',str(FPS),'-i','-','-i',wav,'-c:v','libx264','-preset','medium','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',out],stdin=subprocess.PIPE)
with sync_playwright() as p:
    br=p.chromium.launch(executable_path=os.environ.get('PW_EXE') or None,args=['--allow-file-access-from-files'])
    pg=br.new_page(viewport={'width':1080,'height':1920});pg.goto(f'file://{D}/duel.html');pg.wait_for_timeout(500)
    for n in range(int(total*FPS)):
        pg.evaluate('s=>render(s)',state(n/FPS));ff.stdin.write(pg.screenshot(type='jpeg',quality=92))
    br.close()
ff.stdin.close();ff.wait();print(out,total,'s')
