import queue
import threading
import pyautogui
import numpy as np
import time

class MouseController:
    def __init__(self, screen_width=1920, screen_height=1080,
                 cam_width=1280, cam_height=720,
                 base_smoothing=6.0,
                 min_smoothing=2.0,
                 speed_scale=0.1):
        
        self.screen_w = screen_width
        self.screen_h = screen_height
        self.cam_w = cam_width
        self.cam_h = cam_height
        
        self.base_smoothing = base_smoothing
        self.min_smoothing = min_smoothing
        
        self.prev_smooth_x = self.screen_w // 2
        self.prev_smooth_y = self.screen_h // 2
        self.prev_target_x = self.screen_w // 2
        self.prev_target_y = self.screen_h // 2

        # 防止鼠标移动到角落时程序崩溃
        pyautogui.FAILSAFE = False
        
        self.mouse_queue = queue.Queue(maxsize=1)
        self.mouse_thread = threading.Thread(target=self._mouse_worker, daemon=True)
        self.mouse_thread.start()

    def _mouse_worker(self):
        while True:
            try:
                x, y = self.mouse_queue.get(timeout=1)
                pyautogui.moveTo(x, y, _pause=False)
                self.mouse_queue.task_done()
            except queue.Empty:
                continue

    def map_to_screen(self, x_cam_norm, y_cam_norm, ratio=0.85):
        """
        映射坐标。
        注意：main.py 已经做过 cv2.flip(frame, 1)，所以这里的 x_cam_norm 
        已经是镜像后的坐标（你在画面右边，x就是大数值）。
        因此，我们直接映射，不需要再做一次 x_mirror = roi_w - x。
        """
        # 转为像素坐标
        x_cam = x_cam_norm * self.cam_w
        y_cam = y_cam_norm * self.cam_h

        # 计算有效区域 (ROI)
        roi_w = self.cam_w * ratio
        roi_h = self.cam_h * ratio
        left = (self.cam_w - roi_w) / 2
        top = (self.cam_h - roi_h) / 2

        # 限制在 ROI 内
        x_clamped = np.clip(x_cam, left, left + roi_w)
        y_clamped = np.clip(y_cam, top, top + roi_h)

        # 修正轴对称 (移除镜像反转，直接映射)
        # 计算相对于 ROI 左上角的偏移
        x_rel = x_clamped - left
        y_rel = y_clamped - top
        
        screen_x = np.interp(x_rel, [0, roi_w], [0, self.screen_w])
        screen_y = np.interp(y_rel, [0, roi_h], [0, self.screen_h])

        return int(screen_x), int(screen_y)

    def _adaptive_smooth(self, target_x, target_y):
        dx = target_x - self.prev_target_x
        dy = target_y - self.prev_target_y
        speed = np.hypot(dx, dy)

        if speed < 5: 
            dynamic_smoothing = self.base_smoothing
        elif speed < 50: 
            t = (speed - 5) / 45
            dynamic_smoothing = self.base_smoothing - t * (self.base_smoothing - self.min_smoothing)
        else:
            dynamic_smoothing = self.min_smoothing

        smooth_x = self.prev_smooth_x + (target_x - self.prev_smooth_x) / dynamic_smoothing
        smooth_y = self.prev_smooth_y + (target_y - self.prev_smooth_y) / dynamic_smoothing

        self.prev_smooth_x, self.prev_smooth_y = smooth_x, smooth_y
        self.prev_target_x, self.prev_target_y = target_x, target_y
        return int(smooth_x), int(smooth_y)

    def move_mouse(self, x_norm, y_norm, ratio=0.85):
        target_x, target_y = self.map_to_screen(x_norm, y_norm, ratio)
        smooth_x, smooth_y = self._adaptive_smooth(target_x, target_y)
        
        if not self.mouse_queue.empty():
            try:
                self.mouse_queue.get_nowait()
            except queue.Empty:
                pass
        self.mouse_queue.put((smooth_x, smooth_y))
        
        return (target_x, target_y), (smooth_x, smooth_y)

    # === 你之前缺失的触发函数就在这里 ===
    def trigger(self, action):
        if action == "NEXT_PAGE":
            # PPT 下一页通用键：PageDown
            pyautogui.press('pagedown')
        elif action == "PREV_PAGE":
            # PPT 上一页通用键：PageUp
            pyautogui.press('pageup')
        elif action == "PLAY_PAUSE":
            # PPT 播放视频通常是 Space
            pyautogui.press('space')