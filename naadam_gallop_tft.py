#!/usr/bin/env python3
"""
Naadam Gallop on Adafruit 1.3" TFT Bonnet (ST7789 240x240) + joystick.
Uses naadam_gallop_tk.py for the game logic (must be in the same folder).
No tkinter / gpiozero / blinka needed: spidev + lgpio + Pillow + numpy.

  python3 naadam_gallop_tft.py             # run on the bonnet
  python3 naadam_gallop_tft.py --png a.png # render one frame to a PNG (no hardware)

Controls: UP = jump, DOWN = duck, A = whip (boost), B = pause, Ctrl+C = quit
"""
import argparse, time
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from naadam_gallop_tk import Game, Inputs, render, W, H


class PilCanvas:
    """Same drawing API as TkCanvas, but draws into a PIL image."""
    def __init__(self):
        self.img = Image.new("RGB", (W, H))
        self.d = ImageDraw.Draw(self.img)
        self.small = self._font(11)
        self.big = self._font(26)

    @staticmethod
    def _font(size):
        for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
        try:
            return ImageFont.load_default(size)
        except Exception:
            return ImageFont.load_default()

    @staticmethod
    def _c(c):
        return tuple(int(max(0, min(255, v))) for v in c)

    def clear(self, color):
        self.d.rectangle((0, 0, W, H), fill=self._c(color))

    def rect(self, color, x, y, w, h):
        if w > 0 and h > 0:
            self.d.rectangle((x, y, x + w - 1, y + h - 1), fill=self._c(color))

    def ellipse(self, color, x, y, w, h):
        if w > 1 and h > 1:
            self.d.ellipse((x, y, x + w, y + h), fill=self._c(color))

    def circle(self, color, cx, cy, r):
        self.ellipse(color, cx - r, cy - r, 2 * r, 2 * r)

    def polygon(self, color, pts):
        self.d.polygon([tuple(p) for p in pts], fill=self._c(color))

    def line(self, color, p1, p2, width=1):
        self.d.line([tuple(p1), tuple(p2)], fill=self._c(color), width=max(1, int(width)))

    def text(self, txt, cx, cy, color, big=False):
        f = self.big if big else self.small
        try:
            self.d.text((cx, cy), txt, fill=self._c(color), font=f, anchor="mm")
        except Exception:
            self.d.text((cx - 4 * len(txt), cy - 6), txt, fill=self._c(color), font=f)


class Hardware:
    """ST7789 over spidev + joystick/buttons over lgpio (BCM pins of the bonnet)."""
    DC, RST, BL = 25, 24, 26
    JOY = dict(up=17, down=27, left=22, right=23, center=4, a=5, b=6)

    def __init__(self, rot=180, yoff=80, swap=False, speed=40_000_000):
        import lgpio, spidev
        self.lg, self.swap, self.yoff = lgpio, swap, yoff
        self.h = None
        for chip in (0, 4):
            try:
                self.h = lgpio.gpiochip_open(chip)
                for p in self.JOY.values():
                    lgpio.gpio_claim_input(self.h, p, lgpio.SET_PULL_UP)
                for p in (self.DC, self.RST, self.BL):
                    lgpio.gpio_claim_output(self.h, p, 1)
                break
            except Exception as e:
                print("gpiochip", chip, "ajillahgui:", e)
                self.h = None
        if self.h is None:
            raise SystemExit("GPIO neej bolsongui")
        self.spi = spidev.SpiDev()
        self.spi.open(0, 0)                       # CE0
        self.spi.max_speed_hz = speed
        self.spi.mode = 0
        self._init(rot)
        lgpio.gpio_write(self.h, self.BL, 1)      # backlight on

    def _cmd(self, c, data=None):
        self.lg.gpio_write(self.h, self.DC, 0)
        self.spi.writebytes([c])
        if data:
            self.lg.gpio_write(self.h, self.DC, 1)
            self.spi.writebytes(list(data))

    def _init(self, rot):
        lg, h = self.lg, self.h
        lg.gpio_write(h, self.RST, 1); time.sleep(0.05)
        lg.gpio_write(h, self.RST, 0); time.sleep(0.05)
        lg.gpio_write(h, self.RST, 1); time.sleep(0.15)
        madctl = {0: 0x08, 90: 0x68, 180: 0xC8, 270: 0xA8}[rot]
        self._cmd(0x01); time.sleep(0.15)          # software reset
        self._cmd(0x11); time.sleep(0.12)          # sleep out
        self._cmd(0x3A, [0x55])                    # 16-bit colour
        self._cmd(0x36, [madctl])
        self._cmd(0x21)                            # inversion on
        self._cmd(0x13); time.sleep(0.01)
        self._cmd(0x29); time.sleep(0.1)           # display on

    def show(self, img):
        a = np.asarray(img, dtype=np.uint16)
        r, g, b = (a[..., 2], a[..., 1], a[..., 0]) if self.swap else (a[..., 0], a[..., 1], a[..., 2])
        v = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
        buf = v.astype(">u2").tobytes()
        y0, y1 = self.yoff, self.yoff + H - 1
        self._cmd(0x2A, [0, 0, 0, W - 1])
        self._cmd(0x2B, [y0 >> 8, y0 & 255, y1 >> 8, y1 & 255])
        self._cmd(0x2C)
        self.lg.gpio_write(self.h, self.DC, 1)
        try:
            self.spi.writebytes2(buf)
        except AttributeError:
            for i in range(0, len(buf), 4096):
                self.spi.writebytes(list(buf[i:i + 4096]))

    def read(self):
        rd = lambda n: self.lg.gpio_read(self.h, self.JOY[n]) == 0
        return rd("up"), rd("down"), rd("a"), rd("b")

    def close(self):
        try:
            self.lg.gpio_write(self.h, self.BL, 0)
            self.spi.close()
        except Exception:
            pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--png", help="render one frame to this PNG and exit (no hardware)")
    ap.add_argument("--rot", type=int, default=180, choices=[0, 90, 180, 270])
    ap.add_argument("--yoff", type=int, default=80)
    ap.add_argument("--swap", action="store_true", help="swap red/blue if colours look wrong")
    ap.add_argument("--fps", type=int, default=30)
    a = ap.parse_args()

    cv = PilCanvas()
    game, inp = Game(), Inputs()
    if a.png:
        inp.set(True, False, False, False); game.update(1 / 30, inp)   # start stage
        inp.set(False, False, False, False)
        for _ in range(150):
            game.update(1 / 30, inp)
        render(cv, game)
        cv.img.save(a.png)
        print("saved", a.png)
        return

    hw = Hardware(a.rot, a.yoff, a.swap)
    last = time.perf_counter()
    frame = 1.0 / a.fps
    print("Naadam Gallop ajillaj bna (Ctrl+C garah)")
    try:
        while True:
            now = time.perf_counter()
            dt = min(now - last, 0.05)
            last = now
            inp.set(*hw.read())
            game.update(dt, inp)
            render(cv, game)
            hw.show(cv.img)
            sleep = frame - (time.perf_counter() - now)
            if sleep > 0:
                time.sleep(sleep)
    except KeyboardInterrupt:
        pass
    finally:
        hw.close()


if __name__ == "__main__":
    main()
