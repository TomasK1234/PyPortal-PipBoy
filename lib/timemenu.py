from screen import screen
from adafruit_display_text.label import Label

class timemenu(screen):
    def __init__(self, x, y, name, font):
        super().__init__(x, y, name)
        textLabel = Label(font, text="", color=0x00D100)
        textLabel.x = 60
        textLabel.y = 100
        textLabel.scale = 3
        self.append(textLabel)
        self.text = ""
            
