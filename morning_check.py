from luma.core.interface.serial import spi
from luma.lcd.device import st7735
from PIL import Image, ImageDraw, ImageFont
import RPi.GPIO as GPIO
import time
from dataclasses import dataclass, field
from typing import List
import requests
import time

# source venv/bin/activate


@dataclass
class WeatherInfo:
    morning_temperature: float = 0
    day_temperature: float = 0
    rain_probability: float = 0

    def __post_init__(self):
        weather_data = requests.get(
            "https://api.open-meteo.com/v1/forecast?latitude=47.287&longitude=8.592&hourly=temperature_2m,precipitation_probability&timezone=Europe%2FBerlin&forecast_days=1"
        ).json()
        self.rain_probability = max(
            weather_data["hourly"]["precipitation_probability"][7:16]
        )
        self.morning_temperature = round(
            sum(weather_data["hourly"]["temperature_2m"][7:12]) / 5, 1
        )
        self.day_temperature = round(
            sum(weather_data["hourly"]["temperature_2m"][12:17]) / 5, 1
        )

    def print_temperature(self, draw, coor):
        if self.morning_temperature < 0 or self.day_temperature < 0:
            draw(
                coor,
                f"Morning: {self.morning_temperature}, noon: {self.day_temperature}",
                fill="blue",
            )
        elif self.morning_temperature > 27 or self.day_temperature > 27:
            draw(
                coor,
                f"Morning: {self.morning_temperature}, noon: {self.day_temperature}",
                fill="red",
            )
        else:
            draw(
                coor,
                f"Morning: {self.morning_temperature}, noon: {self.day_temperature}",
            )

    def print_rain(self, draw, coor):
        draw(
            coor,
            f"Rain probability: {self.rain_probability}%",
            fill="blue" if self.rain_probability > 50 else "white",
        )


@dataclass
class TrainInfo:
    train_one_delay: int = 0
    train_one_remaining_time: int = 0
    train_one_departure: time.struct_time = field(default_factory=time.localtime)
    train_two_delay: int = 0
    train_two_departure: time.struct_time = field(default_factory=time.localtime)
    train_two_remaining_time: int = 0

    def __post_init__(self):
        t = time.localtime(time.time())
        train_response = requests.get(
            f"https://transport.opendata.ch/v1/connections?from=Erlenbach%20ZH&to=K%C3%BCsnacht%20ZH&time={t.tm_hour}:{t.tm_min}"
        ).json()

        dt1 = train_response["connections"][0]["from"]["departureTimestamp"]
        self.train_one_delay = train_response["connections"][0]["from"]["delay"]
        self.train_one_departure = time.localtime(dt1)
        self.train_one_remaining_time = time.localtime(dt1 - time.time()).tm_min

        dt2 = train_response["connections"][1]["from"]["departureTimestamp"]
        self.train_two_delay = train_response["connections"][1]["from"]["delay"]
        self.train_two_departure = time.localtime(dt2)
        self.train_two_remaining_time = time.localtime(dt2 - time.time()).tm_min

    def print_train_1(self, draw, coor):
        draw(
            coor,
            f"At {time.strftime("%H:%M", self.train_one_departure)} in {self.train_one_remaining_time+self.train_one_delay} min,  {self.train_one_delay} delay",
            fill="red" if self.train_one_delay > 3 else "white",
        )

    def print_train_2(self, draw, coor):
        draw(
            coor,
            f"At {time.strftime("%H:%M", self.train_two_departure)} in {self.train_two_remaining_time+self.train_two_delay} min,  {self.train_two_delay} delay",
            fill="red" if self.train_two_delay > 3 else "white",
        )


GPIO.setmode(GPIO.BCM)


serial = spi(port=0, device=0, gpio_DC=25, gpio_RST=27)
device = st7735(serial, width=128, height=128, v_offset=1, bgr=True)
counter = 0
try:
    while counter < 30:

        weather_info = WeatherInfo()
        train_info = TrainInfo()
        display = Image.new("RGB", (device.width, device.height))

        draw = ImageDraw.Draw(display)
        weather_info.print_temperature(draw.text, (0, 0))
        weather_info.print_rain(draw.text, (0, 20))
        draw.text((0, 40), "Train info:")
        train_info.print_train_1(draw.text, (0, 60))
        train_info.print_train_2(draw.text, (0, 80))
        t = time.localtime(time.time())
        draw.text((0, 100), time.strftime("%d.%m.%Y %H:%M", t))
        device.display(display)

        time.sleep(60)
        counter += 1


except KeyboardInterrupt:
    print("Exiting...")

finally:
    print("Execution finished")
    GPIO.cleanup()
