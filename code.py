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

async def fetch_json(url):
    # yield so other tasks can run
    await asyncio.sleep(0)

    # blocking HTTP request
    response = pyportal.network.fetch(url)
    if "adafruit" in url: # the adafruit api returns the time, so doesn't have to be formatted
        data = response
    else:
        data = response.json()

    # yield again after request
    await asyncio.sleep(0)
    return data

# Load Main Menu

async def loadMenuImproved(font, pyportal):
    global current_color
    current_color = (128, 0, 128)  # purple while loading

    awaitValue = 0.1

    # -------------------------
    # Screens
    # -------------------------
    mainMenu = screen(0, 0, "main")
    await asyncio.sleep(awaitValue)
    timeMenu = timemenu(0, 0, "time", font)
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

    pyportal.get_local_time()
    t = time.localtime()
    timeMenu.text = "{:02}:{:02}:{:02}".format(t.tm_hour, t.tm_min, t.tm_sec)


    await asyncio.sleep(awaitValue)

    # -------------------------
    # Weather fetch
    # -------------------------
    
    # Query IP geolocation API
    gps = await fetch_with_retry("http://ip-api.com/json",retries=10,delay=2)
    lat, lon = gps["lat"], gps["lon"]
    # Get weather data
    url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={weatherKey}&units=metric"
    data = await fetch_with_retry(url, retries=10, delay=2)

    if data:
        temp = data["main"]["temp"]
        icon = data["weather"][0]["icon"]
        description = data["weather"][0]["description"]
        name = data["name"]

        description = description.split(" ")
        description = " ".join(word[:1].upper() + word[1:].lower() for word in description if word)

        # Display icon
        weatherIcon = spriteGroup("weather icon",1,110,70,icon)

        weatherMenu.append(weatherIcon)

        weatherMenu.top = name
        weatherMenu.bottom = f"{description}, {temp}°C"
        top, bottom = center_and_scale_two_lines(weatherMenu.top, weatherMenu.bottom, font)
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
        lbl_top = numLabel(font, text_top, scale, color, "top")
        lbl_bottom = numLabel(font, text_bottom, scale, color, "bottom")

        top_w, top_h = lbl_top.bounding_box[2], lbl_top.bounding_box[3]
        bot_w, bot_h = lbl_bottom.bounding_box[2], lbl_bottom.bounding_box[3]
        top_w = top_w * scale
        top_h = top_h * scale
        bot_w = bot_w * scale
        bot_h = bot_h * scale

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

        # Only animate if the current screen is the animation one
        if current.name == "time" or current.name == "weather":
            for sprite in current:
                # Yield control at the start of each iteration
                #await asyncio.sleep(0)  

                # Update sprite if it is a sprite group
                if isinstance(sprite, spriteGroup):
                    sprite.update()

                # Update labels for different screens
                if current.name == "time":
                    if isinstance(sprite, Label):
                        sprite.text = current.text

                # Yield again after each sprite update
                #await asyncio.sleep(0)

        # Yield to other tasks before the next frame
        await asyncio.sleep(0.01)


def animateSync(font):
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

            # Check which screen is active
            if current == screens[0]:
                for sprite in screens[0]:  # assuming screens[0] is iterable of Buttons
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
    global current, current_color, t1
    while True:
        current_color = (0, 0, 255)  # signal time update
        
        #t2 = time.time()
        #minutes_passed = int((t2 - t1) // 60)
        
        #if minutes_passed > 0:
        #    t1 = t2  # update reference time
        #    actualTime = screens[1].text.split(":")
            
            # increment minutes properly
         #   new_minutes = int(actualTime[1]) + minutes_passed
         #   new_hours = int(actualTime[0]) + new_minutes // 60
         #   new_minutes = new_minutes % 60
         #   new_hours = new_hours % 24
            
          #  screens[1].text = new_hours + ":" + new_minutes

        t = time.localtime()
        screens[1].text = "{:02}:{:02}:{:02}".format(t.tm_hour, t.tm_min, t.tm_sec)
        
        await asyncio.sleep(0.1)  # yield to other tasks

async def led_updater(): # Used for testing
    global current_color
    while True:
        pixel[0] = current_color
        await asyncio.sleep(0.01)

loading = True

async def loading_animation():
    global loading
    while loading:
        for sprite in current:
            if isinstance(sprite, spriteGroup):
                sprite.update()
        await asyncio.sleep(0.1)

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

    loading = True
    asyncio.create_task(loading_animation())

    screens = await loadMenuImproved(font, pyportal) #this may block sometimes
    loading = False   

    t1 = time.time()

    # Main Menu

    board.DISPLAY.root_group = screens[0]
    current = screens[0]
    
    tasks = {}
    tasks["animate"] = asyncio.create_task(animateImproved(font))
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

    # Backlight WILL blink off briefly here
    board.DISPLAY.brightness = 1.0

    # Freeze display, connect WiFi
    pyportal.network.connect()

    # Restore again just in case
    board.DISPLAY.brightness = 1.0


    asyncio.run(main())
  
