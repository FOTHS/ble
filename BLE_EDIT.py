from machine import UART, Pin, ADC, PWM
import time

uart_ble = UART(0, baudrate=9600, tx=Pin(16), rx=Pin(17))

# PWM 초기화
pwm_pin = Pin(3)	# GPIO3 핀 설정
pwm = PWM(pwm_pin)
pwm.duty_u16(0)		# 초기에는 PWM 출력 중지

buzzer = Pin(12, Pin.OUT)
relay = Pin(13, Pin.OUT)

adc_voltage = ADC(Pin(26))
adc_lux = ADC(Pin(27))

VREF = 3.3
ADC_RES = 65535

# 음계 주파수 정의 (Hz)
TONE_FREQUENCIES = {
    'B4': 494,
    'C5': 523,
    'D5': 587,
    'E5': 659,
    'F5': 698,
    'F5#': 740,
    'G5': 784,
    'A5': 880,
    'B5': 988,
    'C6': 1046,
    'D6': 1175
}

# 멜로디와 해당 음 길이 정의
MELODY_1 = [
    ('G5', 0.5), ('G5', 0.5), ('A5', 0.5), ('A5', 0.5), ('G5', 0.5), ('G5', 0.5), ('E5', 1.0),
    ('G5', 0.5), ('G5', 0.5), ('E5', 0.5), ('E5', 0.5), ('D5', 2.0),
    ('G5', 0.5), ('G5', 0.5), ('A5', 0.5), ('A5', 0.5), ('G5', 0.5), ('G5', 0.5), ('E5', 1.0),
    ('G5', 0.5), ('E5', 0.5), ('D5', 0.5), ('E5', 0.5), ('C5', 2.0)
]

MELODY_2 = [
    ('E5', 0.5), ('D5', 0.5), ('C5', 0.5), ('D5', 0.5), ('E5', 0.5), ('E5', 0.5), ('E5', 1.0),
    ('D5', 0.5), ('D5', 0.5), ('D5', 1.0), ('E5', 0.5), ('G5', 0.5), ('G5', 1.0),
    ('E5', 0.5), ('D5', 0.5), ('C5', 0.5), ('D5', 0.5), ('E5', 0.5), ('E5', 0.5), ('E5', 1.0),
    ('D5', 0.5), ('D5', 0.5), ('E5', 0.5), ('D5', 0.5), ('C5', 1.5)
]

# 음 재생 함수
def play_tone(frequency, duration):
    if frequency == 0:
        utime.sleep(duration)
    else:
        pwm.freq(frequency)
        pwm.duty_u16(32768)	# 50% 듀티 사이클
        utime.sleep(duration)
        pwm.duty_u16(0)
        utime.sleep(0.05)	# 음 사이의 간격

# 멜로디1 재생 함수
def play_melody_1():
    for note, duration in MELODY_1:
        frequency = TONE_FREQUENCIES.get(note, 0)
        play_tone(frequency, duration)
        
# 멜로디2 재생 함수
def play_melody_2():
    for note, duration in MELODY_2:
        frequency = TONE_FREQUENCIES.get(note, 0)
        play_tone(frequency, duration)

def read_voltage(adc):
    value = adc.read_u16()
    voltage = (value / ADC_RES) * VREF
    return round(voltage, 3)

def read_lux(adc):
    return round(read_voltage(adc) * 10, 2)

print("	 BLE 제어 대기 중...")
uart_ble.write("BLE -> 스마트폰 연결 완료\n")

while True:
    if uart_ble.any():
        try:
            raw = uart_ble.read()
            print(" 수신된 원시 데이터:", raw)
            
            data = raw.decode('utf-8').strip().upper()
            print(" 디코딩된 명령:", data)
            
            if data == '>V1':
                voltage = read_voltage(adc_voltage)
                print(" 전압:", voltage)
                uart_ble.write(f"전압: {voltage:.3f} V\n")
            
            elif data == '>T1':
                lux = read_lux(adc_lux)
                print(" 조도:", lux)
                uart_ble.write(f"조도: {lux:.2f} %\n")
                
            elif data == '>B1':
                buzzer.value(1)
                uart_ble.write("버져 ON\n")
                print("버져 on")
            elif data == '>B0':
                buzzer.value(0)
                uart_ble.write("버져 OFF\n")
                print("버져 off")
            elif data == '>R1':
                relay.value(1)
                uart_ble.write("릴레이 ON\n")
                print("릴레이 on")
            elif data == '>R0':
                relay.value(0)
                uart_ble.write("릴레이 OFF\n")
                print("릴레이 off")
            elif data == '>M11':
                play_melody_1()
                uart_ble.write("멜로디1 ON\n")
                print("멜로디1 ON")
            elif data == '>M10':
                pwm.deinit()
                uart_ble.write("멜로디1 OFF\n")
                print("멜로디1 OFF")
            elif data == '>M21':
                play_melody_2()
                uart_ble.write("멜로디2 ON\n")
                print("멜로디2 ON")
            elif data == '>M20':
                pwm.deinit()
                uart_ble.write("멜로디2 OFF\n")
                print("멜로디2 OFF")
            else:
                uart_ble.write("알 수 없는 명령\n")
        except Exception as e:
            print("  오류 발생:", e)
            uart_ble.write("처리 중 오류 발생\n")
    time.sleep(0.1)
                              