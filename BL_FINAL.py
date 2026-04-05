from machine import UART, Pin, ADC
import time

# HC-06과 UART0으로 연결 (TX=GPIO16, RX=GPIO17, 9600bps)
uart_ble = UART(0, baudrate=9600, tx=Pin(16), rx=Pin(17))

# 출력 제어 핀
buzzer = Pin(12, Pin.OUT)
relay = Pin(13, Pin.OUT)

# ADC 입력 핀
adc_voltage = ADC(Pin(26))  # ADC0
adc_temp = ADC(Pin(27))     # ADC1

# 상수
VREF = 3.3
ADC_RES = 65535  # 16비트 해상도 기준 (0~65535)

# 전압 읽기 함수
def read_voltage(adc):
    value = adc.read_u16()
    voltage = (value / ADC_RES) * VREF
    return round(voltage, 3)

# 온도 읽기 함수 (0~3.3V → 0~33°C)
def read_temperature(adc):
    return round(read_voltage(adc) * 10, 2)

print("✅ BLE 제어 대기 중...")
uart_ble.write("📡 BLE → 스마트폰 연결 완료\n")

# 명령 처리 루프
while True:
    if uart_ble.any():
        try:
            raw = uart_ble.read()
            print("📥 수신된 원시 데이터:", raw)

            data = raw.decode('utf-8').strip().upper()
            print("✅ 디코딩된 명령:", data)

            if data == '>V1':
                voltage = read_voltage(adc_voltage)
                print("📊 전압:", voltage)
                uart_ble.write(f"전압: {voltage:.3f} V\n")

            elif data == '>T1':
                temperature = read_temperature(adc_temp)
                print("🌡️ 온도:", temperature)
                uart_ble.write(f"온도: {temperature:.2f} °C\n")

            elif data == '>B1':
                buzzer.value(1)                              
                uart_ble.write("버저 ON\n")
                print("버져 on")

            elif data == '>B0':
                buzzer.value(0)
                uart_ble.write("버저 OFF\n")
                print("버져 off")

            elif data == '>R1':
                relay.value(1)
                uart_ble.write("릴레이 ON\n")
                print("릴레이 on")

            elif data == '>R0':
                relay.value(0)
                uart_ble.write("릴레이 OFF\n")
                print("릴레이 off")

            else:
                uart_ble.write("알 수 없는 명령\n")

        except Exception as e:
            print("❌ 오류 발생:", e)
            uart_ble.write("처리 중 오류 발생\n")

    time.sleep(0.1)
