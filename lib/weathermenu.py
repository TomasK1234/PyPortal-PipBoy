from screen import screen
from adafruit_display_text.label import Label

class weathermenu(screen):
    def __init__(self, x, y, name, font):
        super().__init__(x, y, name)
        self.top = ""
        self.bottom = ""
