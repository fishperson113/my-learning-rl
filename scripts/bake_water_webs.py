"""Bake two independent, seamless Voronoi edge masks into the red/green channels."""
from pathlib import Path
import subprocess

import numpy as np


def web(rng, size=128, cells=9):
    sites = np.indices((cells, cells)).reshape(2, -1).T
    sites = (sites + rng.uniform(.15, .85, sites.shape)) * size / cells
    pixels = np.indices((size, size)).transpose(1, 2, 0) + .5
    delta = (pixels[:, :, None, :] - sites + size / 2) % size - size / 2
    nearest = np.partition((delta**2).sum(axis=-1), 1, axis=-1)[..., :2]
    gap = np.sqrt(nearest[..., 1]) - np.sqrt(nearest[..., 0])
    return np.clip(1 - gap / 3.6, 0, 1)


if __name__ == "__main__":
    rng = np.random.default_rng(3406)
    masks = np.stack([web(rng), web(rng), np.zeros((128, 128))], axis=-1)
    path = Path(__file__).resolve().parents[1] / "summer-scene/assets/art/water_webs.png"
    subprocess.run(["magick", "-size", "128x128", "-depth", "8", "rgb:-", "PNG24:" + str(path)],
                   input=np.rint(masks * 255).astype(np.uint8).tobytes(), check=True)
