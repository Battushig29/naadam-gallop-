# Naadam Gallop (나담 갤럽)

몽골 나담 축제의 말 달리기를 소재로 한 횡스크롤 레이싱 게임입니다.
Raspberry Pi 5 + Python 3.

A side-scrolling horse-racing game based on the Mongolian Naadam festival.
Runs on Raspberry Pi 5 with Python 3.

## 파일 구성 / Files

| 파일 | 설명 |
| --- | --- |
| `naadam_gallop_tk.py` | 게임 규칙(`Game`)과 그리기(`render`). PC에서는 tkinter 창으로 실행 |
| `naadam_gallop_tft.py` | Adafruit 1.3" TFT 보닛(ST7789, 240x240) + 조이스틱으로 실행. `naadam_gallop_tk.py`가 같은 폴더에 있어야 함 |

## 실행 방법 / How to run

### Raspberry Pi 5 + TFT 보닛 (조이스틱, 버튼)

```bash
# 필요한 라이브러리 (tkinter, gpiozero 불필요)
sudo apt install python3-spidev python3-lgpio python3-pil python3-numpy
# SPI를 켜야 합니다: sudo raspi-config → Interface Options → SPI → Enable

python3 naadam_gallop_tft.py

# 색이 이상하면 (빨강/파랑 반전)
python3 naadam_gallop_tft.py --swap

# 하드웨어 없이 한 장면만 PNG로 저장
python3 naadam_gallop_tft.py --png frame.png
```

종료는 `Ctrl+C`.

### PC (키보드, tkinter 창)

```bash
python3 naadam_gallop_tk.py --scale 4
```

Windows에서는 `python3` 대신 `py`를 사용하세요.

### 규칙 자동 테스트 / Logic self-test (no window)

```bash
python3 naadam_gallop_tk.py --selftest
```

## 조작 방법 / Controls

| 동작 | 키보드 (PC) | 조이스틱/버튼 (TFT 보닛) |
| --- | --- | --- |
| 점프 | ↑ / W | 조이스틱 위 |
| 숙이기 | ↓ / S | 조이스틱 아래 |
| 채찍질(가속) / 시작 | Space / Z | 버튼 A |
| 일시정지 | P / X | 버튼 B |
| 종료 | Esc | Ctrl+C |

## 게임 규칙 / Rules

- 3개 코스(초원, 고비 사막, 산악)를 모두 1등으로 통과하면 ALL CLEAR.
- 장애물(바위, 울타리, 새)을 점프/숙이기로 피하세요. 부딪히면 잠시 느려집니다.
- 채찍질은 스태미나를 소모하며, 바닥나면 회복될 때까지 쓸 수 없습니다.
