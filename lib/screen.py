import time
import board
from adafruit_pyportal import PyPortal
from adafruit_bitmap_font import bitmap_font
from adafruit_display_text.label import Label
import adafruit_touchscreen
from displayio import Group
import displayio


class screen(Group):
    def __init__(self, x, y, name):
        super().__init__()
        self.x = x
        self.y = y
        self.name = name
        try:
            image_file = open("/icons/"+self.name+".bmp", "rb")
            image = displayio.OnDiskBitmap(image_file)
            image_sprite = displayio.TileGrid(image, pixel_shader=getattr(image, 'pixel_shader', displayio.ColorConverter()))
            self.append(image_sprite)
        except:
            pass
