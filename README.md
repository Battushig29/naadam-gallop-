# Naadam Gallop (나담 갤럽)

몽골 나담 축제의 말 달리기를 소재로 한 횡스크롤 레이싱 게임입니다.
Raspberry Pi 5 + Python 3 + Adafruit 1.3" TFT Bonnet (ST7789, 240x240, 조이스틱).

A side-scrolling horse-racing game based on the Mongolian Naadam festival.
Runs on Raspberry Pi 5 with the Adafruit 1.3" TFT Bonnet (240x240) and its joystick.

## 파일 구성 / Files

| 파일 | 설명 |
| --- | --- |
| `naadam_gallop_tk.py` | 게임 규칙(`Game`)과 그리기(`render`) |
| `naadam_gallop_tft.py` | TFT 보닛 화면 출력(ST7789, SPI)과 조이스틱/버튼 입력(lgpio). 위 파일을 불러와 사용하므로 같은 폴더에 있어야 함 |

## 실행 방법 / How to run (Raspberry Pi 5)

```bash
# 필요한 라이브러리
sudo apt install python3-spidev python3-lgpio python3-pil python3-numpy
# SPI를 켜야 합니다: sudo raspi-config → Interface Options → SPI → Enable

python3 naadam_gallop_tft.py

# 색이 이상하면 (빨강/파랑 반전)
python3 naadam_gallop_tft.py --swap

# 하드웨어 없이 한 장면만 PNG로 저장
python3 naadam_gallop_tft.py --png frame.png
```

종료는 `Ctrl+C`.

## 조작 방법 / Controls

| 동작 | 입력 |
| --- | --- |
| 점프 | 조이스틱 위 |
| 숙이기 | 조이스틱 아래 |
| 채찍질(가속) / 시작 | 버튼 A |
| 일시정지 | 버튼 B |
| 종료 | Ctrl+C |

## 게임 규칙 / Rules

- 3개 코스(초원, 고비 사막, 산악)를 모두 1등으로 통과하면 ALL CLEAR.
- 장애물(바위, 울타리, 새)을 점프/숙이기로 피하세요. 부딪히면 잠시 느려집니다.
- 채찍질은 스태미나를 소모하며, 바닥나면 회복될 때까지 쓸 수 없습니다.
