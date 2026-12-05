"""Bake a seamless micro-relief normal map aligned to the meadow pigment atlas."""
from pathlib import Path
import subprocess
import numpy as np

art = Path(__file__).resolve().parents[1] / "summer-scene/assets/art"
size = 256
raw = subprocess.check_output(["magick", str(art/"meadow_ground.png"), "-resize", "256x256!",
                               "-colorspace", "gray", "-depth", "8", "gray:-"])
pigment = np.frombuffer(raw, np.uint8).reshape(size,size).astype(float) / 255
freq = np.fft.fftfreq(size)
radius = freq[:,None]**2 + freq[None,:]**2
spectrum = np.fft.fft2(np.random.default_rng(1704).normal(size=(size,size)))
height = 3 * pigment
for width, strength in [(4., 1.8), (1.5, .65)]:
    field = np.fft.ifft2(spectrum * np.exp(-2*np.pi**2*width**2*radius)).real
    height += strength * field / field.std()
dx, dy = [(np.roll(height,-1,axis=i)-np.roll(height,1,axis=i))*.5 for i in (1,0)]
n = np.stack((-dx,-dy,np.ones_like(dx)),axis=-1)
n /= np.linalg.norm(n,axis=-1,keepdims=True)
pixels = np.round((n*.5+.5)*255).astype(np.uint8)
subprocess.run(["magick","-size","256x256","-depth","8","rgb:-","PNG24:"+str(art/"meadow_normal.png")],
               input=pixels.tobytes(),check=True)
