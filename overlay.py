from __future__ import annotations
import time
import cv2
import numpy as np
from airppt_types import DebugFrameInfo, OverlayConfig, VisionDebugInfo

HAND_CONNECTIONS = [
    (0,1),(1,2),(2,3),(3,4),(0,5),(5,6),(6,7),(7,8),
    (5,9),(9,10),(10,11),(11,12),(9,13),(13,14),(14,15),(15,16),
    (13,17),(17,18),(18,19),(19,20),(0,17)
]

def calc_fps(prev_ts: float):
    now = time.time()
    dt = max(now - prev_ts, 1e-6)
    return 1.0 / dt, now

def frame_brightness(frame_bgr) -> float:
    # Use a faster subsampling for brightness calculation
    gray = cv2.cvtColor(frame_bgr[::4, ::4], cv2.COLOR_BGR2GRAY)
    return float(gray.mean())

def draw_overlay(frame, info: DebugFrameInfo, config: OverlayConfig):
    h, w = frame.shape[:2]

    # 1. Draw Active Region Box
    if config.show_active_region:
        rw, rh = int(w * config.active_region_ratio), int(h * config.active_region_ratio)
        x1, y1 = (w - rw) // 2, (h - rh) // 2
        cv2.rectangle(frame, (x1, y1), (x1+rw, y1+rh), (0, 255, 0), 2)
        cv2.putText(frame, "Active Region", (x1, y1-10), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)

    # 2. Draw Hand Skeleton
    if info.vision.landmarks:
        # Denormalize landmarks to pixel coords
        px_points = [(int(p[0]*w), int(p[1]*h)) for p in info.vision.landmarks]
        
        # Connections
        for a, b in HAND_CONNECTIONS:
            cv2.line(frame, px_points[a], px_points[b], (200, 200, 200), 2)
        
        # Joints - Color based on state
        color = (0, 255, 255) # Default Yellow
        if info.system.state_name == "Pointer": color = (0, 0, 255) # Red
        elif info.system.state_name == "Command": color = (255, 0, 255) # Purple
        
        for p in px_points:
            cv2.circle(frame, p, 3, color, -1)

        # Highlight Index Tip
        idx_x, idx_y = px_points[8]
        cv2.circle(frame, (idx_x, idx_y), 8, (0, 0, 255), -1)

    # 3. HUD Info
    lines = [
        f"Mode: {info.system.state_name}",
        f"Gesture: {info.vision.gesture_name}",
        f"Cooldown: {info.system.cooldown_remaining:.1f}s",
        f"FPS: {info.fps:.0f}",
        f"Light: {info.brightness:.0f} (Th: {config.low_light_threshold:.0f})"
    ]
    
    y0 = 30
    for line in lines:
        cv2.putText(frame, line, (20, y0), cv2.FONT_HERSHEY_SIMPLEX, 
                   config.hud_font_scale, (0, 255, 0), config.hud_thickness)
        y0 += 30

    # 4. Low Light Warning
    # Low light warning
    if info.brightness < config.low_light_threshold:
        text1 = "LOW LIGHT"
        text2 = "WARNING"
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 6
        thickness = 20

        # 两行文字尺寸 (w,h) + baseline(b)
        (w1, h1), b1 = cv2.getTextSize(text1, font, font_scale, thickness)
        (w2, h2), b2 = cv2.getTextSize(text2, font, font_scale, thickness)

        extra_gap = 60  # 两行之间额外空隙（保持你的）

        # 文字块整体尺寸
        block_w = max(w1, w2)
        block_h = h1 + extra_gap + h2

        # 让文字块左上角落在画面中心位置对应的左上角
        # （block 的中心 = 画面中心）
        x_left = (w - block_w) // 2
        y_top  = (h - block_h) // 2

        # 每行的 x：各自行居中到 block 内
        x1 = x_left + (block_w - w1) // 2
        x2 = x_left + (block_w - w2) // 2

        # putText 需要 baseline y：
        # 第一行 baseline = y_top + h1
        # 第二行 baseline = 第一行 baseline + extra_gap + h2
        y1 = y_top + h1
        y2 = y1 + extra_gap + h2

        cv2.putText(frame, text1, (x1, y1), font, font_scale, (0, 0, 255), thickness)
        cv2.putText(frame, text2, (x2, y2), font, font_scale, (0, 0, 255), thickness)


    # 5. Flash Message (Action Feedback)
    now = time.time()
    if info.flash.text and now < info.flash.until_ts:
        text_size = cv2.getTextSize(info.flash.text, cv2.FONT_HERSHEY_SIMPLEX, config.flash_font_scale, config.flash_thickness)[0]
        text_x = (w - text_size[0]) // 2
        text_y = (h + text_size[1]) // 2
        cv2.putText(frame, info.flash.text, (text_x, text_y), 
                   cv2.FONT_HERSHEY_SIMPLEX, config.flash_font_scale, (0, 255, 255), config.flash_thickness)