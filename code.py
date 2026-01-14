import time
import board
from adafruit_pyportal import PyPortal
from adafruit_bitmap_font import bitmap_font
from adafruit_display_text.label import Label
import adafruit_touchscreen
import displayio
from displayio import Group
from adafruit_button import Button
import asyncio
import os
import json
import neopixel

from timemenu import timemenu
from weathermenu import weathermenu
from spriteGroup import spriteGroup
from screen import screen
from numLabel import numLabel

# The whole code works asynchronously. If you don't know how that works, I'd recommend watching this video: https://www.youtube.com/watch?v=oAkLSJNr5zY
# TLDR: await x makes the code jump to whatever other process is currently running, which allows the code to toggle between procedures to make it seem like everything's
# running simultaneously.

# ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# VERY IMPORTANT: If at any point you think this code could be improved in any way, or that something could be added to it, please email tomas@kromholc.com, I would love to hear your thoughts.
# ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

async def fetch_json(url):
    # yield so other tasks can run
    await asyncio.sleep(0)

    # blocking HTTP request - animations will stop (If there's a way around this, email me please)
    response = pyportal.network.fetch(url)
    data = response.json()

    # yield again after request
    await asyncio.sleep(0)
    return data

# Load Main Menu

async def loadMenuImproved(font, pyportal):
    global current_color # Throughout the code I've used current_color to change the LED on the back of the board. This is only done for testing, so you DO NOT need this.
                         # I only used it to determine which procedures were running and when, so that I could debug while trying to make the code asynchronous.
    current_color = (128, 0, 128)  # purple while loading

    awaitValue = 0.1 # You could hard-code the value e.g. await asyncio.sleep(0.1), I just made this variable at the top so I could easily test different values

    # -------------------------
    # Screens
    # -------------------------
    mainMenu = screen(0, 0, "main") # Screens are just displayio Groups that have names so that I could easily access the right icons for each different menu.
    await asyncio.sleep(awaitValue)
    timeMenu = timemenu(0, 0, "time", font) # timemenu and weathermenu are screens that have their own specific attributes. The difference is currently very minimal but I may add more
                                            # to the classes as I continue to develop the project so I like having the distinction there.
                                            # Just to clarify, the class structure is: Group
                                            #                                            |
                                            #                                          Screen
                                            #                                          /   \
                                            #                                   Timemenu    Weathermenu
                                            
                                                                                    
    await asyncio.sleep(awaitValue)
    weatherMenu = weathermenu(0, 0, "weather", font)
    await asyncio.sleep(awaitValue)

    # -------------------------
    # Buttons
    # -------------------------
    buttonTime = Button(x=40, y=20, width=100, height=50, label="Time", label_font=font, label_color=0x00D100, fill_color=0x004700, outline_color=0x001A00)
    buttonWeather = Button(x=180, y=20, width=100, height=50, label="Weather", label_font=font, label_color=0x00D100, fill_color=0x004700, outline_color=0x001A00)
    buttonTimeBack = Button(x=20, y=180, width=100, height=50, label="Back", label_font=font, label_color=0x00D100, fill_color=0x004700, outline_color=0x001A00)
    buttonWeatherBack = Button(x=20, y=180, width=100, height=50, label="Back", label_font=font, label_color=0x00D100, fill_color=0x004700, outline_color=0x001A00)

    mainMenu.append(buttonTime)
    mainMenu.append(buttonWeather)
    timeMenu.append(buttonTimeBack)
    weatherMenu.append(buttonWeatherBack)

    await asyncio.sleep(awaitValue)

    # -------------------------
    # Time fetch
    # -------------------------

    pyportal.get_local_time() # You may notice things like 'pyportal' and 'font' are being pulled out of thin air - they're all declared at the start of the program (bottom of the file)
                              # All the network fetches are made using the PyPortal object.
    t = time.localtime()
    timeMenu.text = "{:02}:{:02}:{:02}".format(t.tm_hour, t.tm_min, t.tm_sec)


    await asyncio.sleep(awaitValue)

    # -------------------------
    # Weather fetch
    # -------------------------
    
    # Get current latitude and longitude
    gps = await fetch_with_retry("http://ip-api.com/json",retries=10,delay=2)
    lat, lon = gps["lat"], gps["lon"]
    # Get weather data
    url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={weatherKey}&units=metric"
    data = await fetch_with_retry(url, retries=10, delay=2)

    if data:
        temp = data["main"]["temp"] # the data returned from the fetching function is in json format, so everything can be easily accessed through keys.
        icon = data["weather"][0]["icon"]
        description = data["weather"][0]["description"]
        name = data["name"]

        description = description.split(" ") # Unfortunately, CircuitPython does not have the string.title() functionality that regular Python has. 
        description = " ".join(word[:1].upper() + word[1:].lower() for word in description if word) # These two lines capitalise every starting letter in description.
                                                                                                    # So "light rain" -> "Light Rain"

        # Display icon
        weatherIcon = spriteGroup("weather icon",1,110,70,icon) # the spriteGroup class is for images and icons displayed on the screen. It contains functionality which allows for animations
                                                                # and updating icons (used for the weatherIcon, which isn't animated but is updated regularly)

        weatherMenu.append(weatherIcon)

        weatherMenu.top = name
        weatherMenu.bottom = f"{description}, {temp}°C"
        top, bottom = center_and_scale_two_lines(weatherMenu.top, weatherMenu.bottom, font) # The weather menu has the location at the top, and the description and temp below it.
                                                                                            # These two Labels (PyPortal's text class) are called top and bottom.
                                                                                            # This function scales and centers the two Labels.
        weatherMenu.append(top)
        weatherMenu.append(bottom)

    else:
        weatherMenu.top = "Weather"
        weatherMenu.bottom = "Unavailable"


    await asyncio.sleep(awaitValue)

    current_color = (0, 0, 0)  # loading finished
    screens = [mainMenu, timeMenu, weatherMenu]
    return screens

# Scale text

def center_and_scale_two_lines(
    text_top,
    text_bottom,
    font,
    max_scale=4,
    min_scale=1,
    color=0x00D100,
    screen_width=320,
    screen_height=240,
    line_gap=6,
):
    for scale in range(max_scale, min_scale - 1, -1):
        lbl_top = numLabel(font, text_top, scale, color, "top") # The top and bottom labels are actually objects of the numLabel class, which inherits from Label but has a 'name' attribute
                                                                # This allows us to differentiate between the 'top' and 'bottom' labels in the weather menu, which is what this function is
                                                                # used for.
        lbl_bottom = numLabel(font, text_bottom, scale, color, "bottom")

        top_w, top_h = lbl_top.bounding_box[2], lbl_top.bounding_box[3]
        bot_w, bot_h = lbl_bottom.bounding_box[2], lbl_bottom.bounding_box[3]
        top_w = top_w * scale
        top_h = top_h * scale
        bot_w = bot_w * scale
        bot_h = bot_h * scale

        # The code looks confusing, but its essenstially trying to fit the text with a big font, if it doesn't fit, it tries a smaller one. Then again. Then again. Until it fits.

        # Both lines must fit horizontally
        if top_w <= screen_width and bot_w <= screen_width:
            total_height = top_h + line_gap + bot_h
            if total_height <= 80:
                # Vertical centering of the block
                start_y = 20

                lbl_top.x = (screen_width - top_w) // 2
                lbl_top.y = start_y

                lbl_bottom.x = (screen_width - bot_w) // 2
                lbl_bottom.y = start_y + top_h + line_gap

                return lbl_top, lbl_bottom

    # Fallback at smallest scale
    scale = min_scale
    lbl_top = numLabel(font, text_top, scale, color, "top")
    lbl_bottom = numLabel(font, text_bottom, scale, color, "bottom")

    top_w, top_h = lbl_top.bounding_box[2], lbl_top.bounding_box[3]
    bot_w, bot_h = lbl_bottom.bounding_box[2], lbl_bottom.bounding_box[3]

    total_height = top_h + line_gap + bot_h
    start_y = (screen_height - total_height) // 2

    lbl_top.x = (screen_width - top_w) // 2
    lbl_top.y = start_y

    lbl_bottom.x = (screen_width - bot_w) // 2
    lbl_bottom.y = start_y + top_h + line_gap

    return lbl_top, lbl_bottom

# Animate sprites

async def animateImproved(font):
    global current, current_color
    while True:
        # Signal that animation task is active
        current_color = (255, 0, 0)  # red

        for sprite in current:
            # Yield control
            await asyncio.sleep(0.01)
            # Update sprite if it is a sprite group
            if isinstance(sprite, spriteGroup):
                sprite.update()

            # Update labels for different screens
            if current.name == "time":
                if isinstance(sprite, Label):
                    sprite.text = current.text

            await asyncio.sleep(0.01)

        # Yield to other tasks before the next frame
        await asyncio.sleep(0.01)


def animateSync(font): # Since the PyPortal object can't connect to Wifi asynchronously, the startup animation is done synchronously.
    time.sleep(0.1)
    for sprite in current:
        if isinstance(sprite, spriteGroup):
            sprite.update()

async def touch_taskImproved(ts, screens):
    global current, current_color
    touching = False

    while True:
        # Signal that touchscreen task is active
        current_color = (0, 255, 0)  # green

        touch = ts.touch_point
        if touch and not touching:
            touching = True

            # --------------------------------------------------------------------------------
            # NOTE: screens[0] = Main Menu. screens[1] = Time Menu. screens[2] = Weather Menu.
            # --------------------------------------------------------------------------------

            # Check which screen is active
            if current == screens[0]:   
                for sprite in screens[0]:
                    if isinstance(sprite, Button) and sprite.contains(touch):
                        if sprite.label == "Time":
                            current = screens[1]
                            board.DISPLAY.root_group = current
                        elif sprite.label == "Weather":
                            current = screens[2]
                            board.DISPLAY.root_group = current

            elif current == screens[1]:
                for sprite in screens[1]:
                    if isinstance(sprite, Button) and sprite.contains(touch):
                        if sprite.label == "Back":
                            current = screens[0]
                            board.DISPLAY.root_group = current

            elif current == screens[2]:
                for sprite in screens[2]:
                    if isinstance(sprite, Button) and sprite.contains(touch):
                        if sprite.label == "Back":
                            current = screens[0]
                            board.DISPLAY.root_group = current

        elif not touch:
            touching = False

        await asyncio.sleep(0.01)  # yield to other tasks

async def updateTimeImproved(screens):
    global current, current_color
    while True:
        current_color = (0, 0, 255)  # signal time update

        t = time.localtime()
        screens[1].text = "{:02}:{:02}:{:02}".format(t.tm_hour, t.tm_min, t.tm_sec)
        
        await asyncio.sleep(0.1)  # yield to other tasks

async def led_updater(): # Used for testing
    global current_color
    while True:
        pixel[0] = current_color
        await asyncio.sleep(0.01)


async def fetch_with_retry(url, retries=5, delay=2):
    for attempt in range(retries):
        try:
            result = await fetch_json(url)
            return result
        except Exception as e:
            print(f"Fetch failed ({attempt+1}/{retries}):", e)
            await asyncio.sleep(delay)

    return None  # total failure

def weatherFetch(weatherMenu, font):
    fetched = False
    for attempt in range(5):
        try:
            response = pyportal.network.fetch("http://ip-api.com/json")
            gps = response.json()
            lat, lon = gps["lat"], gps["lon"]
            url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={weatherKey}&units=metric"
            # blocking HTTP request
            response = pyportal.network.fetch(url)
            data = response.json()
            fetched = True
            break
        except Exception as e:
            print(f"Fetch failed ({attempt+1}/5):", e)



    if fetched:
        temp = data["main"]["temp"]
        icon = data["weather"][0]["icon"]
        description = data["weather"][0]["description"]
        name = data["name"]

        description = description.split(" ")
        description = " ".join(word[:1].upper() + word[1:].lower() for word in description if word)

        weatherMenu.top = name
        weatherMenu.bottom = f"{description}, {temp}°C"

        for sprite in weatherMenu:
            if isinstance(sprite, spriteGroup):
                sprite.changeIcon(icon)
            if isinstance(sprite, Label):
                if sprite.name == "top":
                    newsprite, _ = center_and_scale_two_lines(weatherMenu.top, weatherMenu.bottom, font)
                    weatherMenu.remove(sprite)
                    weatherMenu.append(newsprite)
                elif sprite.name == "bottom":
                    _, newsprite = center_and_scale_two_lines(weatherMenu.top, weatherMenu.bottom, font)
                    weatherMenu.remove(sprite)
                    weatherMenu.append(newsprite)



    else:
        weatherMenu.top = "Weather"
        weatherMenu.bottom = "Unavailable"

async def main():
    global current
    # Load everything
    board.DISPLAY.root_group = loadingScreen
    current = loadingScreen

    tasks = {}
    tasks["animate"] = asyncio.create_task(animateImproved(font))

    screens = await loadMenuImproved(font, pyportal) #this may block sometimes   

    t1 = time.time()

    # Main Menu

    board.DISPLAY.root_group = screens[0]
    current = screens[0]
    
    tasks["touch"] = asyncio.create_task(touch_taskImproved(ts, screens))
    tasks["time"] = asyncio.create_task(updateTimeImproved(screens))   
    #tasks["led"] = asyncio.create_task(led_updater())

    INTERVAL = 60
    next_run = time.monotonic() + INTERVAL

    running = True
    while running:

        if time.monotonic() >= next_run: # Weather update
            next_run += INTERVAL
            weatherFetch(screens[2],font) 
        await asyncio.sleep(0.01)

                

                

if __name__ == "__main__":
    # Get username, key and timezone
    ssid = os.getenv("CIRCUITPY_WIFI_SSID")
    password = os.getenv("CIRCUITPY_WIFI_PASSWORD")
    aio_username = os.getenv("ADAFRUIT_AIO_USERNAME")
    aio_key = os.getenv("ADAFRUIT_AIO_KEY")
    timezone = os.getenv("TIMEZONE")
    weatherKey = os.getenv("WEATHER_KEY")

    spriteGroups = []

    ts = adafruit_touchscreen.Touchscreen(board.TOUCH_XL, board.TOUCH_XR,
                                          board.TOUCH_YD, board.TOUCH_YU,
                                          calibration=((5200, 59000), (5800, 57000)),
                                          size=(320, 240))

    pixel = neopixel.NeoPixel(board.NEOPIXEL, 1, brightness=0.3) # USED FOR DEBUGGING (i.e. test whether something is happening)

    # Fonts

    cwd = ("/"+__file__).rsplit('/', 1)[0]
    font = bitmap_font.load_font(cwd+"/fonts/Helvetica-Bold-16.bdf")
    font.load_glyphs(b'0123456789')


    # Screens
    startup = screen(0,0,"startup")

    loadingScreen = screen(250,150,"loadingscreen")

    # Animations

    eye = spriteGroup("vaultboy", 6, 143, 117)
    loadingDots = spriteGroup("loading", 4, -30, 65) # position is relative to the loadingScreen, which is at the bottom right of the screen
    spriteGroups.append(eye)
    spriteGroups.append(loadingDots)

    startup.append(eye)
    loadingScreen.append(loadingDots)


    board.DISPLAY.root_group = startup
    current = startup

    while not eye.finished:
        animateSync(font)

    board.DISPLAY.brightness = 1.0

    pyportal = PyPortal(status_neopixel=None)

    # Connect to Wifi
    pyportal.network.connect()


    asyncio.run(main())
  
