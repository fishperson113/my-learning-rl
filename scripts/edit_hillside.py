"""Edit Summer's paired 960x540, 30 fps fixed-camera hillside movies with FFmpeg."""
import argparse
import json
import math
import subprocess as sp
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import butter, sosfilt

fonts = Path(__file__).resolve().parents[1] / "summer-scene/assets/ui/fonts"
fps = 30
frames = 1200
def face(size, bold=False):
    return ImageFont.truetype(str(fonts / ("BeVietnamPro-SemiBold.ttf" if bold else "BeVietnamPro-Regular.ttf")),size)

heading, body, label, small = face(32,True),face(22),face(17,True),face(16)
gold, white, mint = "#eabd79","#f4edd9","#ace6cd"
def text(draw,xy,s,font=body,color=white,anchor=None):
    draw.text(xy,s,font=font,fill=color,anchor=anchor)

def sound():
    rate = 48000
    t = np.arange(frames*rate//fps)/rate
    rng = np.random.default_rng(42)
    channels=[]
    for ch in range(2):
        noise=rng.normal(size=len(t))
        stream=sosfilt(butter(3,[380,3200],btype="bandpass",fs=rate,output="sos"),noise)
        air=sosfilt(butter(2,180,fs=rate,output="sos"),noise)
        x=stream*(.017+.004*np.sin(t*.83+ch)) + air*.11
        for start, pitch, volume in [(1.4,392,.032),(2.05,587,.022),(9.2,440,.026),
                                     (15.4,329.63,.026),(23.34,392,.06),(23.64,493.88,.04),
                                     (24.02,587.33,.035),(37.1,329.63,.026)]:
            u=np.maximum(0,t-start)
            env=(1-np.exp(-u*22))*np.exp(-u*1.6)
            x+=volume*env*(np.sin(2*np.pi*pitch*u)+.23*np.sin(2*np.pi*pitch*2.005*u))
        channels.append(x*np.minimum(1,t)*np.clip((40-t)/1.4,0,1))
    with wave.open(str(root/"ambience.wav"),"wb") as f:
        f.setparams((2,2,rate,0,"NONE","not compressed"))
        f.writeframes((np.stack(channels,axis=1)*32767).astype("<i2").tobytes())

class Source:
    def __init__(self,name):
        self.records=list(map(json.loads,(root/(name+".jsonl")).read_text().splitlines()))[1:]
        self.p=sp.Popen(["ffmpeg","-loglevel","error","-i",str(root/(name+"-scene.avi")),"-an","-f","rawvideo","-pix_fmt","rgb24","-"],stdout=sp.PIPE)
        self.index=-1
    def at(self,index):
        while self.index<index:
            data=self.p.stdout.read(960*540*3)
            if len(data)!=960*540*3: raise ValueError(self.index)
            self.image=Image.frombytes("RGB",(960,540),data)
            self.index+=1
        return self.image

def zero(record):
    return sum(record["layers"]["qi"][y*24+x]==0 for y in range(4,11) for x in range(12,19))

def camera(image,rect,size):
    return image.crop(tuple(round(v) for v in rect)).resize(size,Image.Resampling.NEAREST)

def main():
    sound()
    left,right=Source("tu-van-hanh"),Source("san-khi")
    assert left.records[:28]==right.records[:28]
    enc=sp.Popen(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24",
                  "-video_size","1280x720","-framerate","30","-i","-","-i",str(root/"ambience.wav"),
                  "-c:v","libx264","-preset","veryfast","-crf","17","-pix_fmt","yuv420p","-c:a","aac",
                  "-b:a","160k","-movflags","+faststart","-shortest",str(root/"suon-doi-tu-linh.mp4")],stdin=sp.PIPE)
    for i in range(frames):
        sec=i/fps
        if sec < 8:
            src = round(sec * 90 / 8)
        elif sec < 70 / 3:
            src = round(90 + (sec-8) * 330 / (70/3-8))
        else:
            src = min(719, round(i*.6))
        tick=min(47,src//15)
        baseline,treated=left.at(src),right.at(src)
        canvas=Image.new("RGB",(1280,720),"#152622")
        d=ImageDraw.Draw(canvas)
        split=src>=420
        title="Sườn đồi tụ linh"
        text(d,(36,10),title,heading)
        text(d,(1244,30),"THIÊN ĐẠO    /    SEED 42",label,gold,"rm")
        if not split:
            wide=(48,65,912,433)
            ease=lambda t: (1-math.cos(math.pi*min(1,max(0,t))))*.5
            follow = ease((sec-9.0)/3.8)
            near=(460+45*follow,179+55*follow,827+45*follow,335+55*follow)
            zoom=ease((sec-2.8)/2.3)*(1-ease((sec-14.2)/2.8))
            crop=[a+(b-a)*zoom for a,b in zip(wide,near)]
            canvas.paste(camera(treated,crop,(1280,544)),(0,56))
            if 4.8<sec<13:
                def deer(k):
                    a=next(e for e in right.records[k]["entities"] if e["kind"]=="herbivore")
                    return np.array([a["x"],a["y"]])
                # Match the viewer's interpolation from the preceding world snapshot.
                u=src%15/15
                cell=deer(max(0,tick-1))*(1-u)+deer(tick)*u
                x=(48+(cell[0]+.5)*36-crop[0])*1280/(crop[2]-crop[0])
                y=56+(18+(cell[1]+.72)*36-crop[1])*544/(crop[3]-crop[1])
                d.arc((x-19,y-4,x+19,y+9),12,168,fill=gold,width=3)
            if sec<3.6:
                h="Một người bên suối, ba người trên sườn đông."
                desc="Mỗi vệt sáng đi từ ô góp linh khí về người đang tu luyện."
            elif sec<8:
                h="Khí đã cạn. Hươu vẫn còn lá."
                desc="Ở bãi ăn đầu tiên, linh khí về 0 khi cây vẫn còn 5 đơn vị thức ăn."
            elif sec<14.2:
                h="Hết lá, hươu mới rời bãi."
                desc="Theo dấu vàng đến cây kế tiếp. Hươu tự tìm thức ăn trong mô phỏng."
            else:
                h="Vệt khí thưa dần trên sườn đông."
                desc="Các ô cạn lâu chuyển màu tro. Ba tu sĩ vẫn tiếp tục hút ở những ô còn khí."
        else:
            for x,img,record,tag,color in [(0,baseline,left.records[tick],"Tự vận hành",white),
                                           (642,treated,right.records[tick],"Thiên Đạo san khí",mint)]:
                canvas.paste(camera(img,(466,136,865,476),(638,544)),(x,56))
                d.rounded_rectangle((x+14,70,x+260,131),radius=5,fill="#192d29")
                text(d,(x+26,73),tag,label,color)
                text(d,(x+26,99),f"{zero(record)} / 49 ô cạn khí",small)
            h="Cùng sườn đồi, hai diễn biến."
            desc="Cả hai bắt đầu giống hệt nhau. Chỉ phía phải nhận một lần san linh khí."
            if sec>30:
                h="San khí giúp đất hồi màu. Vùng hút vẫn còn."
                desc="Linh khí được phân phối lại. Khi tu sĩ tiếp tục hút, các ô bên phải lại cạn dần."
        d.rectangle((36,624,40,688),fill=gold if not split else mint)
        text(d,(56,614),h,heading)
        text(d,(57,664),desc,body,"#cbdbcc")
        enc.stdin.write(canvas.tobytes())
    enc.stdin.close()
    if enc.wait(): raise RuntimeError("encoding failed")
    for source in (left,right):
        source.p.stdout.close()
        source.p.wait()
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path,help="Directory containing both replays and their -scene.avi captures")
    root=parser.parse_args().directory.resolve()
    main()
