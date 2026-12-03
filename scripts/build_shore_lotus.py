"""Four shoreline lotus clusters for the meadow ground shader (16 px each)."""
from pathlib import Path
from PIL import Image, ImageDraw

atlas = Image.new("RGBA",(64,16))
for variant in range(4):
    tile = Image.new("RGBA",(16,16))
    pen = ImageDraw.Draw(tile)
    pads = [(4,9),(10,6)] if variant % 2 else [(5,7),(11,10),(4,12)]
    for x,y in pads:
        pen.ellipse((x-3,y-1,x+3,y+2),fill="#396257")
        pen.ellipse((x-3,y-2,x+3,y+1),fill=["#95af58","#849e52"][variant//2])
        pen.line((x-2,y-1,x,y-1),fill="#b9be72")
        pen.point((x+2,y),fill="#527e64")
    if variant != 1:
        x,y = pads[0]
        pen.polygon([(x-3,y-4),(x-1,y-3),(x,y-6),(x+1,y-3),(x+3,y-4),(x+2,y-1),(x-2,y-1)],fill="#d99599")
        pen.line((x-1,y-3,x,y-2),fill="#f8cfb3")
        pen.point((x+1,y-2),fill="#e6bd65")
    atlas.paste(tile,(variant*16,0))
atlas.save(Path(__file__).resolve().parents[1]/"summer-scene/assets/art/shore_lotus.png")
