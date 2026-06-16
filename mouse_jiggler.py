"""Keep Windows session active by simulating mouse movement."""

import argparse
import ctypes
import sys
import time
from datetime import datetime


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

INPUT_MOUSE = 0
MOUSEEVENTF_MOVE = 0x0001
ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001
ES_DISPLAY_REQUIRED = 0x00000002


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_ulong),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class _INPUTUNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_ulong),
        ("union", _INPUTUNION),
    ]


def get_cursor_pos() -> tuple[int, int]:
    point = POINT()
    if not user32.GetCursorPos(ctypes.byref(point)):
        raise OSError("Не удалось получить позицию курсора")
    return point.x, point.y


def send_relative_mouse_move(dx: int, dy: int) -> None:
    """SendInput registers as real user activity; SetCursorPos often does not."""
    extra = ctypes.c_ulong(0)
    mouse_input = MOUSEINPUT(
        dx=dx,
        dy=dy,
        mouseData=0,
        dwFlags=MOUSEEVENTF_MOVE,
        time=0,
        dwExtraInfo=ctypes.pointer(extra),
    )
    inp = INPUT(type=INPUT_MOUSE, union=_INPUTUNION(mi=mouse_input))
    sent = user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
    if sent != 1:
        raise OSError("SendInput не удалось отправить движение мыши")


def prevent_sleep() -> None:
    """Keep display and system awake while the script is running."""
    kernel32.SetThreadExecutionState(
        ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED
    )


def sleep_with_keepalive(seconds: int) -> None:
    """Sleep in short chunks while refreshing the keep-awake state."""
    end = time.monotonic() + seconds
    while True:
        prevent_sleep()
        remaining = end - time.monotonic()
        if remaining <= 0:
            break
        time.sleep(min(30, remaining))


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


def move_to_point(current_x: int, current_y: int, target_x: int, target_y: int) -> tuple[int, int]:
    dx = target_x - current_x
    dy = target_y - current_y
    while dx != 0 or dy != 0:
        step_x = max(-120, min(120, dx))
        step_y = max(-120, min(120, dy))
        send_relative_mouse_move(step_x, step_y)
        dx -= step_x
        dy -= step_y
        current_x += step_x
        current_y += step_y
        time.sleep(0.02)
    return current_x, current_y


def nudge_mouse() -> None:
    """Minimal movement when the full path cannot be completed."""
    send_relative_mouse_move(1, 0)
    time.sleep(0.05)
    send_relative_mouse_move(-1, 0)


def jiggle_mouse() -> None:
    prevent_sleep()
    start_x, start_y = get_cursor_pos()
    screen_w, screen_h = get_screen_size()
    path = build_path(start_x, start_y, screen_w, screen_h)

    current_x, current_y = start_x, start_y
    for x, y in path[1:]:
        current_x, current_y = move_to_point(current_x, current_y, x, y)
        time.sleep(0.03)

    if (current_x, current_y) != (start_x, start_y):
        move_to_point(current_x, current_y, start_x, start_y)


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
        default=60,
        help="Интервал между движениями в секундах (по умолчанию: 60)",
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
    prevent_sleep()
    log("Режим «не гасить экран» включён")

    try:
        while True:
            try:
                jiggle_mouse()
                log("Курсор сдвинут")
            except OSError as exc:
                log(f"Ошибка движения мыши: {exc}. Пробую минимальный сдвиг...")
                try:
                    prevent_sleep()
                    nudge_mouse()
                    log("Минимальный сдвиг выполнен")
                except OSError as retry_exc:
                    log(f"Минимальный сдвиг не удался: {retry_exc}. Продолжаю работу...")
            except Exception as exc:
                log(f"Неожиданная ошибка: {exc}. Продолжаю работу...")

            if args.once:
                break

            sleep_with_keepalive(args.interval)
    except KeyboardInterrupt:
        log("Остановлено пользователем")
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
