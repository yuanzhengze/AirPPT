import tkinter as tk
import time

class CenterOSD:
    def __init__(self, screen_w: int, screen_h: int):
        self.root = tk.Tk()
        self.root.withdraw()

        self.win = tk.Toplevel(self.root)
        self.win.overrideredirect(True)       # 无边框
        self.win.attributes("-topmost", True) # 置顶
        self.win.attributes("-alpha", 0.85)   # 半透明
        self.win.configure(bg="black")

        self.label = tk.Label(
            self.win,
            text="",
            fg="white",
            bg="black",
            font=("Segoe UI", 32, "bold"),
            padx=20,
            pady=12
        )
        self.label.pack()

        self.screen_w = screen_w
        self.screen_h = screen_h
        self.until_ts = 0.0

        self.hide()
        self.last_text = ""
        self.last_show_ts = 0.0

    def show(self, text: str, duration: float = 0.9):
        now = time.time()
        if text == self.last_text and (now - self.last_show_ts) < 0.2:
            self.until_ts = now + duration  # 只延长显示，不重算位置
            return
        self.last_text = text
        self.last_show_ts = now

        self.label.config(text=text)

        # 先显示出来，确保窗口真实尺寸可用
        if not self.win.winfo_viewable():
            self.win.deiconify()

        self.win.update_idletasks()
        w = self.win.winfo_reqwidth()
        h = self.win.winfo_reqheight()

        x = (self.screen_w - w) // 2
        y = (self.screen_h - h) // 2
        self.win.geometry(f"{w}x{h}+{x}+{y}")

        self.until_ts = time.time() + duration
        self.win.deiconify()

    def hide(self):
        self.win.withdraw()

    def tick(self):
        if time.time() > self.until_ts:
            self.hide()
        try:
            self.root.update()
        except tk.TclError:
            pass


def main():
    """
    OpenCV 右上角悬浮窗版本：
    - 保留 app_debug 的窗口/overlay/HUD
    - 接入 GestureEngine + MouseController（后端真实逻辑）
    """
    import os
    import time
    import cv2
    import mediapipe as mp
    import tkinter as tk

    from airppt_types import VisionDebugInfo, SystemStateInfo, FlashMessage, OverlayConfig, DebugFrameInfo
    from overlay import draw_overlay, calc_fps, frame_brightness
    from controller2 import MouseController
    from gesture_engine import GestureEngine

    HELP_TEXT = [
        "Keys:",
        "  q / ESC: quit",
        "  h: toggle help",
        "  p: pause/resume backend",
        "  r: toggle Active Region box",
        "  +/-: change ActiveRegion ratio",
        "  [ ]: adjust low-light threshold",
    ]

    model_path = os.path.join(os.path.dirname(__file__), "hand_landmarker.task")
    if not os.path.exists(model_path):
        raise FileNotFoundError(
            f"找不到模型文件: {model_path}\n"
            "请把 hand_landmarker.task 放到入口脚本同目录。"
        )

    BaseOptions = mp.tasks.BaseOptions
    HandLandmarker = mp.tasks.vision.HandLandmarker
    HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
    RunningMode = mp.tasks.vision.RunningMode

    # 跟新版保持一致：阈值更“灵敏”（0.5） :contentReference[oaicite:5]{index=5}
    options = HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=model_path),
        running_mode=RunningMode.VIDEO,
        num_hands=1,
        min_hand_detection_confidence=0.5,
        min_hand_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )

    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FPS, 30)  # 尝试更低延迟 :contentReference[oaicite:6]{index=6}
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    cam_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    cam_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    # 右上角 OpenCV 悬浮窗（沿用 app_debug 的方式） :contentReference[oaicite:7]{index=7}
    WIN = "AirPPT Debug (OpenCV Overlay)"
    cv2.namedWindow(WIN, cv2.WINDOW_NORMAL)
    win_w, win_h = 400, 225
    cv2.resizeWindow(WIN, win_w, win_h)

    root = tk.Tk()
    root.withdraw()
    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()
    root.destroy()

    osd = CenterOSD(screen_w, screen_h)
    # osd.show("OSD TEST", duration=2.0)
 
    cv2.moveWindow(WIN, screen_w - win_w - 10, 10)
    cv2.setWindowProperty(WIN, cv2.WND_PROP_TOPMOST, 1)

    # 后端逻辑：控制器 + 手势引擎 
    controller = MouseController(screen_w, screen_h, cam_w, cam_h)
    engine = GestureEngine()
    config = OverlayConfig()

    flash = FlashMessage("", 0.0)
    show_help = True
    paused = False

    prev_ts = time.time()

    with HandLandmarker.create_from_options(options) as landmarker:
        while True:
            ok, frame = cap.read()
            if not ok:
                break

            # 镜像（你现有链路都是 flip 后再映射；controller2 也说明 main 已 flip）:contentReference[oaicite:9]{index=9}
            frame = cv2.flip(frame, 1)

            # fps / brightness
            fps, prev_ts = calc_fps(prev_ts)
            brightness = frame_brightness(frame)

            state_name = "Neutral"
            gesture_name = "N/A"
            action_event = ""
            cooldown_remaining = 0.0
            landmarks = None
            index_tip = None
            target_screen = None
            smoothed_screen = None

            if paused:
                state_name = "Paused"
                gesture_name = "OFF"
            else:
                # mediapipe detect
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
                ts_ms = int(time.time() * 1000)
                result = landmarker.detect_for_video(mp_image, ts_ms)

                if result.hand_landmarks:
                    lms = result.hand_landmarks[0]
                    landmarks = [(float(p.x), float(p.y), float(p.z)) for p in lms]
                    index_tip = (landmarks[8][0], landmarks[8][1])

                    state_name, gesture_name, action_event = engine.process(landmarks)
                    cooldown_remaining = engine.get_cooldown()

                    # Pointer：移动鼠标（并把 target/smoothed 反馈到 overlay）
                    if state_name == "Pointer" and action_event == "MOVE_MOUSE":
                        ix, iy = index_tip
                        (tx, ty), (sx, sy) = controller.move_mouse(ix, iy, ratio=config.active_region_ratio)
                        target_screen = (tx, ty)
                        smoothed_screen = (sx, sy)

                    # Command：触发动作，同时 Flash 提示 
                    elif state_name == "Command" and action_event:
                        #新增：比6退出手势
                        if action_event == "EXIT":
                            flash.text = "EXIT"
                            flash.until_ts = time.time() + 0.6
                            osd.show("👋  退出", duration=0.8)
                            break
                        
                        try:
                            controller.trigger(action_event)

                            # 右上角 OpenCV 小窗里的提示（保留）
                            flash.text = action_event
                            flash.until_ts = time.time() + 1.2

                            # ✅ 屏幕居中泡泡提示（新增）
                            pretty = {
                                "PLAY_PAUSE": "⏯  播放 / 暂停",
                                "NEXT_PAGE":  "➡  下一页",
                                "PREV_PAGE":  "⬅  上一页",
                            }.get(action_event, action_event)

                            osd.show(pretty, duration=0.9)

                        except Exception as e:
                            flash.text = f"ERR: {str(e)[:18]}"
                            flash.until_ts = time.time() + 1.5
                            osd.show("⚠  ERROR", duration=1.0)


                else:
                    # 没检测到手：清空历史，避免 wave 误判积累
                    engine.wrist_history.clear()

            info = DebugFrameInfo(
                vision=VisionDebugInfo(
                    landmarks=landmarks,
                    gesture_name=gesture_name,
                    index_tip=index_tip,
                    target_screen=target_screen,
                    smoothed_screen=smoothed_screen,
                ),
                system=SystemStateInfo(
                    state_name=state_name,
                    cooldown_remaining=cooldown_remaining,
                    action_event=action_event,
                ),
                fps=fps,
                brightness=brightness,
                flash=flash,
            )

            # 画 overlay
            draw_overlay(frame, info, config)

            # help 文本（沿用 app_debug 的风格）:contentReference[oaicite:12]{index=12}
            if show_help:
                y = 30 + 9 * 28 + 30
                for line in HELP_TEXT:
                    cv2.putText(frame, line, (20, y),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (200, 200, 200), 2)
                    y += 22

            # 右上角小窗
            frame_small = cv2.resize(frame, (win_w, win_h))
            cv2.imshow(WIN, frame_small)
            osd.tick()

            key = cv2.waitKey(1) & 0xFF
            if key in (ord('q'), 27):
                break
            if key == ord('h'):
                show_help = not show_help
            if key == ord('p'):  # space pause/resume
                paused = not paused
                flash.text = "PAUSED" if paused else "RESUMED"
                flash.until_ts = time.time() + 0.8

            # overlay 可调参数保持和 app_debug 一样 :contentReference[oaicite:13]{index=13}
            if key == ord('r'):
                config.show_active_region = not config.show_active_region
            if key in (ord('+'), ord('=')):
                config.active_region_ratio = min(0.95, config.active_region_ratio + 0.05)
            if key in (ord('-'), ord('_')):
                config.active_region_ratio = max(0.10, config.active_region_ratio - 0.05)
            if key == ord('['):
                config.low_light_threshold = max(0.0, config.low_light_threshold - 5.0)
            if key == ord(']'):
                config.low_light_threshold = min(255.0, config.low_light_threshold + 5.0)

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()

