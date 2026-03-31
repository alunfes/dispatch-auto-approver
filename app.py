#!/usr/bin/env python3
import argparse
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

import cv2
import mss
import numpy as np
import pyautogui
from pynput import keyboard

pyautogui.FAILSAFE = True


@dataclass
class Detection:
    label: str
    x: int
    y: int
    score: float


class State:
    pending_click: tuple[int, int] | None = None


def activate_claude_window(app_name: str) -> None:
    script = f'tell application "{app_name}" to activate'
    subprocess.run(["osascript", "-e", script], check=False, capture_output=True)


def notify(title: str, message: str) -> None:
    esc_title = title.replace('"', '\\"')
    esc_msg = message.replace('"', '\\"')
    script = f'display notification "{esc_msg}" with title "{esc_title}"'
    subprocess.run(["osascript", "-e", script], check=False, capture_output=True)


def capture_screen_bgr() -> np.ndarray:
    with mss.mss() as sct:
        shot = np.array(sct.grab(sct.monitors[0]))
    return cv2.cvtColor(shot, cv2.COLOR_BGRA2BGR)


def match_template(screen: np.ndarray, template: np.ndarray, threshold: float):
    result = cv2.matchTemplate(screen, template, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, max_loc = cv2.minMaxLoc(result)
    if max_val < threshold:
        return None
    h, w = template.shape[:2]
    center = (max_loc[0] + w // 2, max_loc[1] + h // 2)
    return center, float(max_val)


def load_templates(templates_dir: Path):
    names = ["always_allow", "allow_once", "allow", "temporary_allow"]
    loaded: list[tuple[str, np.ndarray]] = []
    for name in names:
        path = templates_dir / f"{name}.png"
        if not path.exists():
            continue
        img = cv2.imread(str(path))
        if img is not None:
            loaded.append((name, img))
    if not loaded:
        raise SystemExit(
            "テンプレートが見つかりません。templates/*.png に承認ボタン画像を配置してください。"
        )
    return loaded


def on_press(key, state: State):
    try:
        if key == keyboard.Key.f8 and state.pending_click:
            x, y = state.pending_click
            pyautogui.click(x=x, y=y)
            print(f"[ACTION] clicked candidate at ({x}, {y})")
            state.pending_click = None
    except Exception as exc:
        print(f"[WARN] key handler error: {exc}")


def detect_best_candidate(screen: np.ndarray, templates, confidence: float):
    cands: list[Detection] = []
    for label, tmpl in templates:
        matched = match_template(screen, tmpl, confidence)
        if matched:
            (x, y), score = matched
            cands.append(Detection(label, x, y, score))
    if not cands:
        return None
    cands.sort(key=lambda d: d.score, reverse=True)
    return cands[0]


def run(args):
    templates = load_templates(args.templates_dir)
    state = State()

    listener = keyboard.Listener(on_press=lambda key: on_press(key, state))
    listener.daemon = True
    listener.start()

    mode = "AUTO" if args.auto_approve else "MANUAL(F8)"
    notify("Claude Helper", f"監視開始: mode={mode}")
    print(f"[INFO] started mode={mode}. Press Ctrl+C to stop.")

    last_click_at = 0.0
    try:
        while True:
            activate_claude_window(args.app_name)
            time.sleep(0.2)

            sw, sh = pyautogui.size()
            pyautogui.moveTo(int(sw * args.scroll_x_ratio), int(sh * args.scroll_y_ratio), duration=0.05)
            pyautogui.scroll(args.scroll_amount)

            screen = capture_screen_bgr()
            best = detect_best_candidate(screen, templates, args.confidence)
            if best:
                now = time.time()
                can_click = (now - last_click_at) >= args.click_cooldown
                if args.auto_approve and can_click:
                    pyautogui.click(x=best.x, y=best.y)
                    last_click_at = now
                    print(f"[AUTO] clicked {best.label} score={best.score:.3f} ({best.x}, {best.y})")
                else:
                    state.pending_click = (best.x, best.y)
                    print(f"[DETECT] {best.label} score={best.score:.3f} ({best.x}, {best.y}) -> F8")

            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\n[INFO] stopped.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--app-name", default="Claude")
    parser.add_argument("--interval", type=float, default=2.0)
    parser.add_argument("--scroll-amount", type=int, default=-420)
    parser.add_argument("--scroll-x-ratio", type=float, default=0.75)
    parser.add_argument("--scroll-y-ratio", type=float, default=0.55)
    parser.add_argument("--confidence", type=float, default=0.90)
    parser.add_argument("--click-cooldown", type=float, default=1.2)
    parser.add_argument("--templates-dir", type=Path, default=Path("templates"))
    parser.add_argument("--auto-approve", action="store_true", help="承認候補を自動クリック")
    args = parser.parse_args()
    run(args)


if __name__ == "__main__":
    main()
