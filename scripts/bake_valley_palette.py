"""Bake a 32³ sRGB lookup table for the valley's pixel-art colour pass."""
from pathlib import Path

import numpy as np
from PIL import Image

# Material ramps, followed by the Art Bible's realm, calamity and qi accents.
RAMPS = (
    "111518 25302b 39433b 535a4e 72776a 96988c bfc1af e1e1cb ffffff",
    "222b21 343f29 465638 57673f 687746 78854f 899359 9ba268 b1b581 c7c998",
    "322a26 514035 72543d 916e49 b49162 cfad77 e4bc78 f3e2bb fff6d5",
    "3b2a31 623b39 8c4c3c b0644c ce8061 e59d78 f2bd99",
    "2a3540 394b57 566675 75838f 9aaab3 b9ccd0",
    "183843 215665 367e8a 5aa5ad 82c7c8 b4e6df",
    "3e293b 66445c 906382 b28ba6 d7acc7 ecd1de",
    "6cc24a 3b82f6 f2b705 fff6d5 b38cff 2dd4bf 16201e e4bc78 f3e2bb",
    "412918 80412b e47a39 f5a33f fcdc80 da4b54 984053 594577 8365a4 655fc4",
)


def oklab(rgb):
    linear = np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055) ** 2.4)
    lms = linear @ np.array([[.41222147,.53633254,.05144599],
                             [.21190350,.68069955,.10739696],
                             [.08830246,.28171884,.62997870]]).T
    return np.cbrt(lms) @ np.array([[.21045426,.79361779,-.00407205],
                                    [1.97799850,-2.42859221,.45059371],
                                    [.02590404,.78277177,-.80867577]]).T


def main():
    palette = np.array([list(bytes.fromhex(h)) for h in " ".join(RAMPS).split()], dtype=np.uint8)
    green, blue, red = np.indices((32, 32, 32))
    cells = np.stack((red, green, blue), axis=-1).reshape(-1, 3) / 31
    delta = oklab(cells)[:, None, :] - oklab(palette / 255)
    nearest = (delta ** 2).sum(axis=2).argmin(axis=1)
    out = Path(__file__).resolve().parents[1] / "summer-scene/assets/art/valley_palette.png"
    Image.fromarray(palette[nearest].reshape(32, 1024, 3)).save(out)


if __name__ == "__main__":
    main()
