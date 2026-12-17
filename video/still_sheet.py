import sys, subprocess, glob
from PIL import Image
times=[float(x) for x in sys.argv[2:]]
out=sys.argv[1]
ims=[]
for t in times:
    f=f'build/still_{t:.2f}.png'
    r=subprocess.run(['python3',__import__('os').environ.get('R','render.py'),'--still',str(t),f],capture_output=True,text=True)
    if r.returncode: print(r.stderr[-1500:]); sys.exit(1)
    ims.append(Image.open(f).convert('RGB').resize((360,640)))
cols=min(len(ims),6); rows=(len(ims)+cols-1)//cols
S=Image.new('RGB',(360*cols,640*rows),'white')
for i,im in enumerate(ims): S.paste(im,((i%cols)*360,(i//cols)*640))
S.save(out)
