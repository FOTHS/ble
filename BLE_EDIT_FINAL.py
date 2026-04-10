from machine import UART, Pin, ADC, PWM
import utime
import sys

# 1. 하드웨어 설정
uart_ble = UART(0, baudrate=9600, tx=Pin(16), rx=Pin(17))
pwm = PWM(Pin(3))
pwm.duty_u16(0)

buzzer_pin = Pin(12, Pin.OUT)
relay = Pin(13, Pin.OUT)
adc_voltage = ADC(Pin(26))
adc_lux = ADC(Pin(27))

VREF, ADC_RES = 3.3, 65535

# 2. 음계 및 멜로디 데이터
TONE_FREQUENCIES = {
    'B4': 494, 'C5': 523, 'D5': 587, 'E5': 659, 'F5': 698,
    'F5#': 740, 'G5': 784, 'A5': 880, 'B5': 988, 'C6': 1046, 'D6': 1175
}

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

# 3. 제어용 상태 변수
current_mode = 0  # 0:정지, 1:멜로디1, 2:멜로디2
note_index = 0
last_tick = 0
note_duration_ms = 0
is_tone_on = False

def stop_melody():
    global current_mode, is_tone_on
    current_mode = 0
    is_tone_on = False
    pwm.duty_u16(0)

def play_note_non_blocking(note_name):
    freq = TONE_FREQUENCIES.get(note_name, 0)
    if freq > 0:
        pwm.freq(freq)
        pwm.duty_u16(32768)
    else:
        pwm.duty_u16(0)

def read_voltage(adc):
    value = adc.read_u16()
    voltage = (value / ADC_RES) * VREF
    return round(voltage, 3)

def read_lux(adc):
    lux = adc_lux.read_u16() * VREF / ADC_RES
    percent_lux = max(0, min(100, (lux - 2.11) / (2.88 - 2.11) * 100))
    return round(percent_lux, 2)

print("BLE 제어 대기 중...")
uart_ble.write("BLE Connected\n")

while True:
    # --- [PART 1: UART 명령어 수신] ---
    if uart_ble.any():
        try:
            raw = uart_ble.read()
            data = raw.decode('utf-8').strip().upper()
            print("수신:", data)
            
            if data == '>V1':
                v = read_voltage(adc_voltage)
                print("전압:", v)
                uart_ble.write(f"V: {v:.3f}V\n")
            elif data == '>L1':
                p = read_lux(adc_lux)
                print("조도:", p)
                uart_ble.write(f"L: {lux:6.2f}%\n")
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
            
            # 멜로디 제어 (즉시 전환 핵심)
            elif data == '>M11':
                current_mode, note_index = 1, 0
                last_tick = utime.ticks_ms()
                is_tone_on = False # 첫 음 시작 유도
                uart_ble.write("멜로디1 ON\n")
                print("멜로디1 on")
            elif data == '>M10':
                if current_mode == 1: 
                    stop_melody()
                    uart_ble.write("멜로디1 OFF\n")
                    print("멜로디1 off")
                else:
                    uart_ble.write("멜로디1이 재생되고 있지 않음\n")
                    print("멜로디1이 재생되고 있지 않음")
            elif data == '>M21':
                current_mode, note_index = 2, 0
                last_tick = utime.ticks_ms()
                is_tone_on = False
                uart_ble.write("멜로디2 ON\n")
                print("멜로디2 on")
            elif data == '>M20':
                if current_mode == 2: 
                    stop_melody()
                    uart_ble.write("멜로디2 OFF\n")
                    print("멜로디2 off")
                else:
                    uart_ble.write("멜로디2가 재생되고 있지 않음\n")
                    print("멜로디2가 재생되고 있지 않음")
        except Exception as e:
            print("Error:", e)

    # --- [PART 2: 멜로디 재생 엔진 (Ticks 방식)] ---
    if current_mode != 0:
        melody_data = MELODY_1 if current_mode == 1 else MELODY_2
        now = utime.ticks_ms()
        
        # 새로운 음을 재생해야 하는 타이밍인지 확인
        if not is_tone_on:
            note, duration = melody_data[note_index]
            play_note_non_blocking(note)
            note_duration_ms = int(duration * 1000)
            last_tick = now
            is_tone_on = True
            
        # 음 지속 시간이 다 되었는지 확인
        elif utime.ticks_diff(now, last_tick) >= note_duration_ms:
            # 음 사이의 구분을 위해 잠시 끔 (Optional)
            pwm.duty_u16(0)
            utime.sleep_ms(20) 
            
            note_index += 1
            is_tone_on = False # 다음 루프에서 다음 음 재생
            
            if note_index >= len(melody_data):
                note_index = 0 # 무한 반복 (원치 않으면 stop_melody() 호출)

    utime.sleep_ms(10) # CPU 부하 감소 및 UART 안정성
