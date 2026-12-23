import sys, os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
from pyboy import PyBoy
rom=sys.argv[1]; out=sys.argv[2]; frames=int(sys.argv[3]) if len(sys.argv)>3 else 400
keys=sys.argv[4] if len(sys.argv)>4 else ""
py=PyBoy(rom, window="null", sound_emulated=False, cgb=True)
py.set_emulation_speed(0)
if keys:
    for c in keys:
        py.button(c if c!="S" else "start", 8)
        for _ in range(20): py.tick()
        py.button_release(c if c!="S" else "start")
for i in range(frames):
    py.tick()
img=py.screen.image
img.resize((img.width*3, img.height*3), 0).save(out)
print("frames",frames,"->",out, "tilemap_bg[:2]", py.tilemap_background[0][:8] if py.tilemap_background else None)
py.stop()
