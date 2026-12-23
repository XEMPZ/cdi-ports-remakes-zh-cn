import sys, os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
sys.path.insert(0,"zh/tools")
from pyboy import PyBoy
import verify_cjk as VC

glyphs = VC.load_glyphs()
ht = VC.halftiles(glyphs)
print("glyphs",len(glyphs),"halftiles",len(ht))

rom = sys.argv[1]; outdir = sys.argv[2]
os.makedirs(outdir, exist_ok=True)
py = PyBoy(rom, window="null", sound_emulated=False, cgb=True)
py.set_emulation_speed(0)

def cjk_hit():
    mem = py.memory
    tiles = VC.vram_tiles(mem)
    return sum(1 for t in tiles if t in ht)

def tick(n):
    for _ in range(n): py.tick()

def press(name, hold=8, after=20):
    py.button(name); tick(hold); py.button_release(name); tick(after)

def shot(tag):
    im = py.screen.image
    p = os.path.join(outdir, tag+".png")
    im.resize((im.width*3, im.height*3), 0).save(p)
    print("SHOT", tag, "cjk_tiles", cjk_hit(), "frame", py.frame_count, "->", p)

MAP={"U":"up","D":"down","L":"left","R":"right","A":"a","B":"b","S":"start","E":"select"}
for tok in sys.argv[3:]:
    if tok.startswith("W"): tick(int(tok[1:]))
    elif tok.startswith("SHOT:"): shot(tok[5:])
    else: press(MAP[tok])
py.stop()
