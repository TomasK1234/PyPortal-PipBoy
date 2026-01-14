from adafruit_display_text.label import Label

class numLabel(Label):
    def __init__(self, font, text, scale, color, name):
        super().__init__(font, text=text, scale=scale, color=color)
        self.name = name
        
