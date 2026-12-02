"""Cut alternate silhouettes from the approved village concept onto the shared foot pivot."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw

# Coordinates on the 1125 x 750 concept reference. Outline each silhouette by hand.
CUTS = {
    "tree_broad": (47, [(919,628),(922,612),(935,607),(936,598),(950,597),(957,584),(974,582),(985,577),(1004,580),(1013,587),(1028,585),(1048,593),(1055,604),(1064,611),(1067,628),(1057,636),(1045,632),(1036,641),(1023,636),(1001,654),(996,695),(1004,704),(981,708),(986,690),(983,656),(968,642),(952,646),(949,636),(933,638)]),
    "tree_umbrella": (39, [(378,307),(384,291),(396,284),(405,280),(421,281),(429,267),(446,260),(461,258),(476,265),(481,278),(475,288),(453,293),(448,302),(430,302),(420,308),(416,329),(422,335),(408,338),(404,328),(405,310),(391,317),(382,315)]),
    "tree_blossom": (38, [(585,141),(590,131),(598,127),(598,122),(612,120),(619,114),(633,119),(642,121),(644,130),(654,135),(651,143),(641,148),(633,148),(624,155),(625,168),(631,172),(614,173),(618,166),(618,155),(610,148),(597,152),(593,147),(585,147)]),
    "village_cottage": (53, [(109,309),(119,296),(139,276),(139,266),(151,266),(153,259),(168,259),(170,265),(237,258),(241,266),(246,269),(263,296),(280,311),(289,317),(285,324),(278,325),(277,357),(266,359),(266,331),(258,328),(257,360),(242,366),(178,372),(176,377),(160,378),(158,369),(145,373),(142,366),(128,360),(122,362),(122,318),(110,314)]),
    "village_workshop": (54, [(411,327),(427,311),(451,294),(449,288),(460,289),(532,280),(538,283),(544,279),(549,287),(549,293),(567,322),(579,334),(573,339),(563,340),(561,375),(545,381),(532,380),(527,390),(499,396),(481,390),(464,394),(451,389),(449,381),(433,386),(420,381),(418,352),(412,351)]),
    "sect_hall": (61, [(729,81),(739,83),(754,76),(749,69),(745,56),(752,61),(767,61),(783,46),(782,31),(789,38),(843,37),(853,28),(853,40),(870,59),(886,53),(885,62),(878,71),(875,77),(893,83),(906,76),(903,89),(895,98),(894,129),(897,132),(887,144),(842,145),(835,158),(787,159),(790,144),(736,145),(735,135),(744,133),(744,99),(735,96)]),
    "sect_pavilion": (48, [(927,155),(941,153),(949,143),(947,137),(953,132),(962,137),(997,138),(1001,131),(1006,132),(1007,141),(1015,151),(1031,150),(1028,158),(1020,164),(1018,190),(1021,194),(1008,200),(946,200),(942,195),(946,192),(945,166),(934,163)]),
}
VARIANTS = {
    "tree": ["tree_clump", "tree_broad", "tree_umbrella", "tree_bamboo", "tree_blossom"],
    "village": ["village_house", "village_cottage", "village_workshop"],
    "sect": ["sect_gate", "sect_hall", "sect_pavilion"],
}


def build(source, output):
    concept = Image.open(source).convert("RGBA").resize((1125, 750), Image.Resampling.NEAREST)
    for name, (extent, outline) in CUTS.items():
        mask = Image.new("L", concept.size)
        ImageDraw.Draw(mask).polygon(outline, fill=255)
        piece = concept.copy()
        piece.putalpha(mask)
        piece = piece.crop(mask.getbbox())
        piece.thumbnail((extent, extent), Image.Resampling.NEAREST)
        frame = Image.new("RGBA", (64, 64))
        frame.alpha_composite(piece, (32 - piece.width // 2, 53 - piece.height))
        frame.save(output / f"{name}.png")

    bamboo = Image.new("RGBA", (64, 64))
    draw = ImageDraw.Draw(bamboo)
    for x, y, lean in [(22,21,-3),(28,12,-2),(39,16,3),(34,10,2),(25,17,0),(33,23,-2)]:
        draw.line((x,y,x+lean,51), fill="#475736", width=2)
        draw.line((x-1,y,x+lean-1,51), fill="#a2a25b")
        for k in range(y+5,51,7):
            xx = x+round(lean*(k-y)/(51-y))
            draw.line((xx-1,k,xx+1,k),fill="#637140")
        for xx, yy in ((x,y),(x-4,y+4),(x+5,y+1)):
            for dx,dy in ((-7,3),(-5,-3),(-3,6),(3,-4),(7,-1),(6,5),(2,6)):
                draw.polygon([(xx,yy),(xx+dx//2,yy+dy//2-1),(xx+dx,yy+dy)],
                             fill="#a9a94c" if dx<0 else "#798a45")
    bamboo.save(output / "tree_bamboo.png")
    return VARIANTS


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("summer-scene/assets/art"))
    build(Path("docs/art/thien-dao-concept-v1.png"), parser.parse_args().output)
