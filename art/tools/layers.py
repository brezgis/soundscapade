#!/usr/bin/env python3
"""Depth layers: transparent cut-outs that stand between the camera and each
panel's picture. Two per panel as a rule:

  mid   a sharp middle-distance layer (a trunk, a lamp, a railing, a perched bird)
        that slides a little faster than the picture
  near  things almost touching the lens along the bottom edge and corners, which
        slide fastest and are blurred (in --prep) as depth of field

Each layer is generated through Codex's $imagegen with the panel's own picture
attached as a reference, so its light and colour belong to that place.

  python3 layers.py [channel ...] [--jobs 4] [--redo name-mid ...]   generate -> art/raw/<channel>/layers/
  python3 layers.py --prep [channel ...]                             WebP -> art/<channel>/<name>-mid.webp, -near.webp
                                                                     and art/raw/<channel>-layers.jpg to eyeball
"""
import argparse
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ART = Path(__file__).resolve().parent.parent
RAW = ART / "raw"

# channel: (orientation, where its panel pictures are, {panel: {layer: description}})
LAYERS = {
    "wild": ("h", "chain/{}.png", {
        "gibbons": {
            "mid": "a great mossy rainforest bough hung with lianas and bird's-nest ferns reaching in from the upper left corner, with one white-handed gibbon sitting small on it, lit from behind by the sunrise",
            "near": "big wet tropical leaves, a palm frond and fern tips along the bottom edge and the lower corners, backlit warm at their rims",
        },
        "howlers": {
            "mid": "a spreading guanacaste branch draped with vines coming in from the upper right corner, with a mantled howler monkey sitting on it, black with a golden-brown fringe",
            "near": "dry-forest leaves, a few seed pods and tall grass heads along the bottom edge and the lower left corner",
        },
        "bellbird": {
            "mid": "a twisted beech trunk thick with green moss standing along the right edge, a mossy branch reaching out from it with one small olive-green New Zealand bellbird perched on a twig",
            "near": "crown fern fronds and cushions of moss along the bottom edge and the lower corners",
        },
        "lyrebird": {
            "mid": "the crown of a soft tree fern arching in from the upper left corner, and along the bottom a fallen mossy log with one superb lyrebird standing on it, long tail trailing behind",
            "near": "bracken fronds, strips of shed eucalyptus bark and long gum leaves along the bottom edge and the lower right corner",
        },
        "elk-bugling": {
            "mid": "a branch of golden cottonwood leaves reaching in from the upper left corner, and a low clump of flowering yellow rabbitbrush at the bottom right, in low warm side light",
            "near": "dry golden grass with seed heads along the bottom edge and the lower corners",
        },
        "spadefoot-toads": {
            "mid": "a tall saguaro with two arms standing along the right edge and a spindly ocotillo beside it, wet from rain, in dusky storm light",
            "near": "wet desert rocks, a prickly pear pad with raindrops and brittlebush stems along the bottom edge and the lower left corner",
        },
        "loons": {
            "mid": "a leaning lodgepole pine trunk along the left edge with a few dark boughs reaching in from the top left corner, and low shoreline boulders with sedge grass along the bottom, in dusky evening light",
            "near": "reeds, sedges and the tips of pine boughs along the bottom edge and the lower right corner",
        },
        "higurashi": {
            "mid": "an old mossy stone lantern standing at the lower left, and along the right edge a huge cedar trunk with a straw shimenawa rope tied round it, in warm last light",
            "near": "bamboo grass leaves and fern fronds along the bottom edge and the lower corners",
        },
        "nightingale": {
            "mid": "willow branches hanging down from the top left corner, with one small plain brown nightingale singing on a bare twig, dark against the twilight",
            "near": "meadow grasses and cow parsley flower heads along the bottom edge and the lower corners, almost silhouettes",
        },
        "coyotes": {
            "mid": "a Joshua tree standing along the left edge, its spiky arms lit by cool moonlight, with a rounded granite boulder at its foot",
            "near": "creosote twigs, a cholla cactus and desert rocks along the bottom edge and the lower right corner, dark in moonlight",
        },
    }),
    "cities": ("h", "chain/{}.png", {
        "venice-dawn": {
            "mid": "an ornate three-armed Venetian street lamp with pink glass shades standing at the left, and two pigeons on the wet paving at the bottom right, in pale dawn light",
            "near": "the stone base of an arcade column at the right edge and a row of stacked café chairs along the bottom edge",
        },
        "cafe-istanbul": {
            "mid": "a cluster of Turkish mosaic glass lamps hanging down from the top right corner, glowing warm, and the carved back of a wooden chair at the lower left",
            "near": "the edge of a small table along the bottom with a tulip glass of tea on a saucer, sugar cubes and a brass tray",
        },
        "cairo-market": {
            "mid": "pierced brass lanterns and a length of striped fabric hanging down from the top left corner, and a stack of copper trays at the lower right, in dusty daylight",
            "near": "baskets heaped with dried hibiscus, chillies and spices along the bottom edge, and the edge of a hanging scarf at the right",
        },
        "marrakech-adhan": {
            "mid": "the crown of a date palm reaching in from the upper left corner and a terracotta pot of pink bougainvillea on a parapet at the lower right, in warm late light",
            "near": "the edge of a low terrace table along the bottom with a silver teapot, glasses of mint tea and a pierced metal lantern",
        },
        "hongkong-harbour": {
            "mid": "a harbour-front lamp post standing at the right, lit, and an iron mooring bollard with a coil of rope at the lower left, in blue-hour light",
            "near": "a wet metal promenade railing running along the bottom edge with the end of a wooden bench in the lower right corner",
        },
        "seoul-subway": {
            "mid": "a row of hanging grab handles on straps coming down from the top, and a vertical stainless steel pole at the left, under bright carriage light",
            "near": "the end of a row of blue seats and a steel armrest rail in the lower right corner and along the bottom edge",
        },
        "moscow-metro": {
            "mid": "the fluted stainless steel and pink marble edge of an arch column standing along the right edge, with a round brass ceiling lamp hanging at the top left",
            "near": "the end of a marble bench in the lower left corner and a brass handrail along the bottom edge",
        },
        "cafe-ammassalik": {
            "mid": "a simple pendant lamp hanging from the top left, glowing warm, and a frosted wooden window post standing at the right",
            "near": "the edge of a wooden table along the bottom with a lit candle in a glass, a coffee cup and a folded woollen throw",
        },
    }),
    "signals": ("h", "chain/{}.png", {
        "wow-signal": {
            "mid": "a weathered wooden utility pole with insulators and sagging wires standing at the left, and a clump of tall summer grass at its foot, under starlight",
            "near": "tall grass seed heads and a wire farm fence along the bottom edge and the lower right corner, nearly black",
        },
        "aurora-radio": {
            "mid": "two snow-laden black spruces standing at the right edge and a smaller one at the lower left, faintly lit green by aurora",
            "near": "snow-covered spruce boughs reaching in from the upper left corner and a drift of snow with a few dry grass stems along the bottom edge",
        },
        "tohoku-quake": {
            "mid": "a metal cable tray with bundles of hanging cables running along the top, and a rough rock outcrop along the left edge, lit warm by a single lamp",
            "near": "an equipment case and a coil of cable in the lower right corner, dark",
        },
        "uvb76": {
            "mid": "two slender white birch trunks with bare twigs standing at the right edge, cut out cleanly with nothing at all around or between them: no mist, no fog, no pale halo",
            "near": "snowy twigs reaching in from the upper right corner and a rusty fence post with sagging barbed wire in snow at the lower left",
        },
        "gong-station": {
            "mid": "a pair of heavy old military headphones hanging by their band from a hook in the upper right corner, small in the frame, taking up no more than a sixth of the image width",
            "near": "the edge of a desk along the bottom with a blank notepad and pencil, an enamel mug and a glass ashtray",
        },
        "cherry-ripe": {
            "mid": "the lattice base of a radio mast with a concrete guy-wire anchor and taut steel cables rising to the upper right, moonlit",
            "near": "wind-flattened grass tufts and a leaning wooden fence post with wire along the bottom edge and the lower left corner, dark",
        },
        "g06-station": {
            "mid": "the dark wooden bars of a window frame beaded with raindrops along the top and the right edge, with the edge of a curtain",
            "near": "the edge of a desk along the bottom with a pair of headphones, a mug and the corner of a blank notebook with a pencil, lit amber from one side",
        },
    }),
    "below": ("v", "{}-back.png", {
        "damselfish": {
            "mid": "heads of branching staghorn coral rising from the lower left and lower right corners with a purple sea fan, sunlit from above",
            "near": "a soft coral branch reaching in from the left edge and three small blue-green chromis damselfish very close to the camera in the lower right",
        },
        "orcas": {
            "mid": "tall stalks of bull kelp with their bulbs and long blades rising along the left edge toward the surface, backlit green",
            "near": "broad kelp blades reaching in from the lower right corner and a loose rising stream of air bubbles",
        },
        "humpback": {
            "mid": "a rocky fjord wall along the right edge covered in pale plumose anemones and short kelp, fading with distance",
            "near": "a few ribbons of drifting kelp in the lower left corner and scattered flecks of plankton",
        },
        "bearded-seals": {
            "mid": "the underside of sea ice hanging down from the top edge: pale turquoise ice keels, ridges and a few thin brinicle icicles",
            "near": "chunks of brash ice and plates of new ice floating in the upper left and upper right corners, with small bubbles trapped beneath them",
        },
        "blue-whale": {
            "mid": "a drifting swarm of tiny pink krill in the lower left, each one small, loose and scattered",
            "near": "scattered soft flecks of marine snow of different sizes, and two tiny transparent comb jellies in the lower right corner",
        },
        "iceberg-tremor": {
            "mid": "a sheer scalloped wall of blue iceberg ice along the left edge, with cracks, fading into the water",
            "near": "seafloor boulders with pale sponges and a red sea star along the bottom edge",
        },
        "iceberg-calving": {
            "mid": "a few sharp-edged blocks of blue ice tumbling down through the water in the upper right, each trailing a thin stream of bubbles",
            "near": "broken shards of clear ice in the lower left corner and a cloud of fine rising bubbles",
        },
        "upsweep": {
            "mid": "a tall black smoker chimney on a mound of pillow lava at the lower left, venting dark shimmering water, with a cluster of pale tube worms at its base",
            "near": "black basalt rocks along the bottom edge with two pale squat lobsters on them",
        },
        "bloop": {
            "near": "a very few large soft flecks of marine snow scattered in the lower third, dim and blue",
        },
    }),
}

NEAR_BLUR = {"h": 2.6, "v": 1.6}   # px at half size

HOW = {
    "mid": ("Create a middle-distance cut-out layer: {desc}. Sharp, detailed and photorealistic, like a real "
            "photograph of real things, in the same light and colour as the reference."),
    "near": ("Create a close foreground cut-out layer, things almost touching the lens: {desc}. Photorealistic, "
             "like a real photograph of real things, in the same light and colour as the reference, large in "
             "the frame."),
}


def prompt(ch, name, layer, desc):
    orient = LAYERS[ch][0]
    size = "1536x1024 (landscape)" if orient == "h" else "1024x1536 (portrait)"
    keep = ("Leave the outer 12% at the left and right ends of the image empty."
            if orient == "h" else "Leave the outer 12% at the top and bottom of the image empty.")
    return (f"Use the $imagegen tool to create exactly one image at size {size} and save it in the current "
            f"directory as {name}-{layer}.png. Do not write any other files. The attached photograph is only a "
            f"REFERENCE for the place, its light and its colour: do not reproduce it or any of its scenery. "
            f"The new image is a separate layer for a parallax animation, a PNG with a TRANSPARENT background "
            f"(real alpha channel, background: transparent). {HOW[layer].format(desc=desc)} "
            f"Show only those things. Everything else, including the whole middle of the image, must be fully "
            f"transparent: no sky, no ground plane, no water, no scenery, no backdrop, no haze, no glow, no "
            f"colour fill, no shadow on a surface. {keep} Clean natural edges. No text, no lettering, no "
            f"watermark, no border.")


def job(ch, name, layer, desc):
    out = RAW / ch / "layers"
    out.mkdir(parents=True, exist_ok=True)
    fname = f"{name}-{layer}"
    if (out / f"{fname}.png").exists():
        return f"skip {ch}/{fname}"
    ref = RAW / ch / LAYERS[ch][1].format(name)
    if not ref.exists():
        return f"NOREF {ch}/{fname}"
    for attempt in (1, 2):
        with open(out / f"{fname}.log", "w") as log:
            subprocess.run(
                ["nice", "-n", "10", "codex", "exec", "-C", str(out), "--skip-git-repo-check",
                 "-s", "workspace-write", "-c", "model_reasoning_effort=low",
                 prompt(ch, name, layer, desc), "-i", str(ref)],
                stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, timeout=900)
        if (out / f"{fname}.png").exists():
            return f"ok   {ch}/{fname}" + (" (retry)" if attempt == 2 else "")
    return f"FAIL {ch}/{fname}"


def prep(channels):
    from PIL import Image
    for ch in channels:
        orient, refpat, panels = LAYERS[ch]
        tiles = []
        for name, layers in panels.items():
            ref = RAW / ch / refpat.format(name)
            comp = Image.open(ref).convert("RGBA") if ref.exists() else None
            for layer in layers:
                src = RAW / ch / "layers" / f"{name}-{layer}.png"
                if not src.exists():
                    print(f"missing {ch}/{name}-{layer}"); continue
                im = Image.open(src).convert("RGBA")
                lo, hi = im.getchannel("A").getextrema()
                cover = sum(im.getchannel("A").resize((64, 64)).getdata()) / (64 * 64 * 255)
                flag = "  NO ALPHA" if lo > 8 else ("  HEAVY" if cover > 0.55 else "")
                print(f"{ch}/{name}-{layer}: covers {cover:.0%}{flag}")
                if lo > 8:
                    continue
                out = im
                if layer == "near":
                    # depth of field, baked in (canvas filters aren't everywhere): blur with
                    # premultiplied alpha so edges don't halo, at half size since it's soft anyway
                    from PIL import ImageFilter
                    out = im.convert("RGBa").resize((im.width // 2, im.height // 2), Image.LANCZOS)
                    out = out.filter(ImageFilter.GaussianBlur(NEAR_BLUR[orient])).convert("RGBA")
                out.save(ART / ch / f"{name}-{layer}.webp", "WEBP", quality=86, method=6)
                if comp is not None:
                    comp.alpha_composite(im.resize(comp.size))
            if comp is not None:
                tiles.append(comp.convert("RGB"))
        if tiles:
            tw, th = (480, 320) if orient == "h" else (240, 360)
            cols = 4 if orient == "h" else 5
            sheet = Image.new("RGB", (cols * tw, -(-len(tiles) // cols) * th), "#111")
            for i, t in enumerate(tiles):
                sheet.paste(t.resize((tw, th)), ((i % cols) * tw, (i // cols) * th))
            sheet.save(RAW / f"{ch}-layers.jpg", quality=85)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("channels", nargs="*", default=list(LAYERS))
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--redo", nargs="*", default=[])
    ap.add_argument("--prep", action="store_true")
    a = ap.parse_args()
    if a.prep:
        prep(a.channels)
    else:
        jobs = []
        for ch in a.channels:
            for name, layers in LAYERS[ch][2].items():
                for layer, desc in layers.items():
                    if f"{name}-{layer}" in a.redo or name in a.redo:
                        (RAW / ch / "layers" / f"{name}-{layer}.png").unlink(missing_ok=True)
                    jobs.append((ch, name, layer, desc))
        with ThreadPoolExecutor(a.jobs) as pool:
            for line in pool.map(lambda j: job(*j), jobs):
                print(line, flush=True)
