"""Keep Windows session active by simulating mouse movement."""

import argparse
import ctypes
import sys
import time
from datetime import datetime


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


user32 = ctypes.windll.user32


def get_cursor_pos() -> tuple[int, int]:
    point = POINT()
    if not user32.GetCursorPos(ctypes.byref(point)):
        raise OSError("Не удалось получить позицию курсора")
    return point.x, point.y


def set_cursor_pos(x: int, y: int) -> None:
    if not user32.SetCursorPos(x, y):
        raise OSError(f"Не удалось переместить курсор в ({x}, {y})")


def get_screen_size() -> tuple[int, int]:
    width = user32.GetSystemMetrics(0)
    height = user32.GetSystemMetrics(1)
    return width, height


def clamp(value: int, minimum: int, maximum: int) -> int:
    return max(minimum, min(value, maximum))


def build_path(start_x: int, start_y: int, screen_w: int, screen_h: int) -> list[tuple[int, int]]:
    """Build a longer zigzag path across the screen and back to the start."""
    margin = 80
    offsets = [
        (120, 90),
        (260, 40),
        (400, 110),
        (520, 200),
        (450, 320),
        (300, 380),
        (140, 340),
        (0, 250),
        (-100, 130),
        (-140, 0),
        (-60, -110),
        (80, -150),
        (240, -90),
        (380, 0),
        (300, 140),
        (160, 200),
    ]

    points = [(start_x, start_y)]
    for dx, dy in offsets:
        x = clamp(start_x + dx, margin, screen_w - margin)
        y = clamp(start_y + dy, margin, screen_h - margin)
        points.append((x, y))
    points.append((start_x, start_y))
    return points


def jiggle_mouse() -> None:
    start_x, start_y = get_cursor_pos()
    screen_w, screen_h = get_screen_size()
    path = build_path(start_x, start_y, screen_w, screen_h)

    for x, y in path[1:]:
        set_cursor_pos(x, y)
        time.sleep(0.05)

    set_cursor_pos(start_x, start_y)


def log(message: str) -> None:
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] {message}", flush=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Периодически двигает мышь, чтобы сбросить таймер бездействия Windows.",
    )
    parser.add_argument(
        "-i",
        "--interval",
        type=int,
        default=120,
        help="Интервал между движениями в секундах (по умолчанию: 120)",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Выполнить одно движение и завершить работу (для проверки)",
    )
    return parser.parse_args()


def main() -> int:
    if sys.platform != "win32":
        print("Скрипт работает только на Windows.", file=sys.stderr)
        return 1

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    args = parse_args()
    if args.interval < 10:
        print("Интервал должен быть не меньше 10 секунд.", file=sys.stderr)
        return 1

    log("Mouse jiggler запущен. Остановка: Ctrl+C")
    log(f"Интервал: {args.interval} сек.")

    try:
        while True:
            jiggle_mouse()
            log("Курсор сдвинут")

            if args.once:
                break

            time.sleep(args.interval)
    except KeyboardInterrupt:
        log("Остановлено пользователем")
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
