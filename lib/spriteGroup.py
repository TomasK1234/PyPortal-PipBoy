import time
import board
from adafruit_pyportal import PyPortal
from adafruit_bitmap_font import bitmap_font
from adafruit_display_text.label import Label
import adafruit_touchscreen
from displayio import Group
import displayio


class spriteGroup(Group):
    def __init__(self, name, numOfFrames, x, y, icon=None):
        super().__init__()
        self.x = x
        self.y = y
        self.name = name
        self.numOfFrames = numOfFrames
        self.currentFrame = 0
        self.frames = []
        self.icon = icon
        if self.name != "weather icon":
            self.loadFrames(self.frames,self.numOfFrames)
        else:
            self.loadIcon()
        self.finished = False

    # Load frames so they aren't loaded in runtime
    def loadFrames(self,frames,numOfFrames):
        for i in range(0,numOfFrames):
            image_file = open("/icons/"+self.name+"/"+str(i)+".bmp", "rb")
            image = displayio.OnDiskBitmap(image_file)
            image_sprite = displayio.TileGrid(image, pixel_shader=getattr(image, 'pixel_shader', displayio.ColorConverter()))
            self.frames.append(image_sprite)

        self.append(frames[0])

    def loadIcon(self):
        image_file = open("/icons/weatherOptions/"+self.icon+".bmp", "rb")
        image = displayio.OnDiskBitmap(image_file)
        image_sprite = displayio.TileGrid(image, pixel_shader=getattr(image, 'pixel_shader', displayio.ColorConverter()))
        self.append(image_sprite)
        self.frames.append(image_sprite)

    def changeIcon(self, icon):
        self.pop()
        self.frames.pop()
        self.icon = icon
        self.loadIcon()
            
    # Update next frame
    def nextFrame(self):
        self.pop()
        self.append(self.frames[self.currentFrame])

    def update(self):
        self.currentFrame += 1
        if self.currentFrame >= self.numOfFrames:
            if self.name == "vaultboy":  
                time.sleep(2)
                self.finished = True
            else:
                self.currentFrame = 0
                self.nextFrame()
        else:
            self.nextFrame()
