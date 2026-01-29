from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, Tuple, List

NormXYZ = Tuple[float, float, float]
ScreenXY = Tuple[int, int]

@dataclass
class VisionDebugInfo:
    landmarks: Optional[List[NormXYZ]] = None
    gesture_name: str = "N/A"
    index_tip: Optional[Tuple[float, float]] = None
    target_screen: Optional[ScreenXY] = None
    smoothed_screen: Optional[ScreenXY] = None

@dataclass
class SystemStateInfo:
    state_name: str = "Neutral"
    cooldown_remaining: float = 0.0
    action_event: str = ""

@dataclass
class FlashMessage:
    text: str = ""
    until_ts: float = 0.0

@dataclass
class OverlayConfig:
    # === 修改 1: 扩大识别范围 ===
    # 0.6 -> 0.85 (使用 85% 的画面区域)
    active_region_ratio: float = 0.85 
    show_active_region: bool = True
    low_light_threshold: float = 60.0
    hud_font_scale: float = 0.6
    hud_thickness: int = 2
    flash_font_scale: float = 4
    flash_thickness: int = 15

@dataclass
class DebugFrameInfo:
    vision: VisionDebugInfo
    system: SystemStateInfo
    fps: float = 0.0
    brightness: float = 0.0
    flash: FlashMessage = field(default_factory=FlashMessage)