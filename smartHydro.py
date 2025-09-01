import time
import board
import adafruit_dht
from gpiozero import DigitalInputDevice, DigitalOutputDevice, LED
from RPLCD.i2c import CharLCD

# import Adafruit IO REST client.
from Adafruit_IO import Client, Feed, RequestError


# Set to your Adafruit IO key.
ADAFRUIT_IO_KEY = 'your_adafruit_io_key_here'

# Set to your Adafruit IO username.
ADAFRUIT_IO_USERNAME = 'your_adafruit_io_username_here'

# Create an instance of the REST client.
aio = Client(ADAFRUIT_IO_USERNAME, ADAFRUIT_IO_KEY)

try: 
    temp = aio.feeds('temperature')
    hum = aio.feeds('humidity')
    soil = aio.feeds('soil-moisture')
    water_skip = aio.feeds('watering-skip')
except RequestError: 
    feedt = Feed(name="Temperature")
    feedh = Feed(name="Humidity")
    feedm = Feed(name="Soil Moisture")
    feedw = Feed(name="Watering skip")
    temp = aio.create_feed(feedt)
    hum = aio.create_feed(feedh)
    soil = aio.create_feed(feedm)
    water_skip = aio.create_feed(feedw)


dht = adafruit_dht.DHT22(board.D14) # config dht

soil_sensor = DigitalInputDevice(15)  # config soil moisture sensor

green = LED(24)  # config green LED
red = LED(23)   # config blue LED

bumper = DigitalOutputDevice(25)

# Initialize LCD with I2C address (Change 0x27 if yours is different)
lcd = CharLCD('PCF8574', 0x3F)
lcd.clear()


def dashboard():
    try:
        # Read the temperature and humidity from the sensor
        temperature = dht.temperature
        humidity = dht.humidity

        if(soil_sensor.is_active):
            soil_moisture = 'WET'
            green.on()
            red.off()
        else:
            soil_moisture = 'DRY'
            green.off()
            red.on()
        
        # Print the values to the console
        print(f'Temperature: {temperature:.1f} °C, Humidity: {humidity:.1f} %')
        print(f'Soil Moisture: {soil_moisture}')

        aio.send(temp.key, temperature)
        aio.send(hum.key, humidity)
        aio.send(soil.key, soil_moisture)
        
    except RuntimeError as error:
        # Handle errors in reading from the sensor
        print(f'Error: {error.args[0]}')
        time.sleep(2.0) 

    except Exception as error:
        dht.exit()
        raise error 
    
    time.sleep(1.0) 


def lcd_display():
    try:
        # Clear Screen
        lcd.clear()

        # Display Temperature
        lcd.write_string(f'T={dht.temperature:.1f}C H={dht.humidity:.1f}%')

        # Move to Line 2
        lcd.cursor_pos = (1, 0)
        if (soil_sensor.is_active):
            lcd.write_string(f'Soil is WET')

        else:
            lcd.write_string(f'Soil is DRY')

    except RuntimeError as error:
        print(f'LCD Error: {error.args[0]}')
    
    except Exception as error:
        print(f'LCD Exception: {error}')
    
    time.sleep(1.0)


last_skip_time = 0
WATER_SKIP_DURATION = 43200  # 12 hours in seconds

# Tell the system to skip watering if it has rained recently
def watering_skip():
    global last_skip_time
    water_skip_status = aio.receive('watering-skip').value  # Read button feed
    current_time = time.time()

    if water_skip_status == 1:
        print("Watering Skip Button Pressed. Watering disabled for next 24 hours.")
        last_skip_time = current_time
        aio.send('watering-skip', 0)  # Reset button after press

    # Check if skip is active
    if (current_time - last_skip_time) < WATER_SKIP_DURATION:
        return True
    else:
        return False


# Insert code to water plant here
# For example, you can use a water bumper to water plant
def water_plant():
    bumper.on()  # Activate the water pump

def stop_watering():
    bumper.off()  # Deactivate the water pump


while True:
    dashboard()
    lcd_display()
    
    if (not watering_skip() and not soil_sensor.is_active and dht.temperature < 30 and dht.humidity < 60):
        water_plant()
    else:
        stop_watering()
    
