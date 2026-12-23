import sys, os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
from pyboy import PyBoy
rom = sys.argv[1]; outdir = sys.argv[2]
os.makedirs(outdir, exist_ok=True)
py = PyBoy(rom, window="null", sound_emulated=False, cgb=True)
py.set_emulation_speed(0)
def hold(name, frames=10, extra=25):
    py.button(name)
    for _ in range(frames): py.tick()
    py.button_release(name)
    for _ in range(extra): py.tick()
def shot(tag):
    im = py.screen.image
    p = os.path.join(outdir, tag + ".png")
    im.resize((im.width*3, im.height*3), 0).save(p)
    print("SHOT", p, "frame", py.frame_count)
for tok in sys.argv[3:]:
    if tok.startswith("W"):
        for _ in range(int(tok[1:])): py.tick()
    elif tok.startswith("SHOT:"):
        shot(tok[5:])
    else:
        hold({"U":"up","D":"down","L":"left","R":"right","A":"a","B":"b","S":"start","E":"select"}[tok])
py.stop()
