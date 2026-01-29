import time
import math
import collections

# MediaPipe 关键点索引（保持不变）
WRIST = 0
THUMB_CMC, THUMB_MCP, THUMB_IP, THUMB_TIP = 1, 2, 3, 4
INDEX_MCP, INDEX_PIP, INDEX_DIP, INDEX_TIP = 5, 6, 7, 8
MIDDLE_MCP, MIDDLE_PIP, MIDDLE_DIP, MIDDLE_TIP = 9, 10, 11, 12
RING_MCP, RING_PIP, RING_DIP, RING_TIP = 13, 14, 15, 16
PINKY_MCP, PINKY_PIP, PINKY_DIP, PINKY_TIP = 17, 18, 19, 20


class GestureEngine:
    def __init__(self):
        self.wrist_history = collections.deque(maxlen=10)
        self.last_action_time = 0.0
        self.cooldown_duration = 1.0

        # === 新增：比 6 退出状态 ===
        self.six_start_time = None
        self.SIX_THRESHOLD = 1.0  # 需持续 1 秒

    def _dist(self, p1, p2):
        return math.hypot(p1[0] - p2[0], p1[1] - p2[1])

    def _is_finger_extended(self, landmarks, finger_tip_idx, finger_pip_idx):
        wrist = landmarks[WRIST]
        tip = landmarks[finger_tip_idx]
        pip = landmarks[finger_pip_idx]
        return self._dist(wrist, tip) > self._dist(wrist, pip) * 0.9

    def process(self, landmarks_3d) -> tuple[str, str, str]:
        """
        处理单手手势。
        :param landmarks_3d: 一只手的 21 个关键点 [(x,y,z), ...]
        :return: (category, detail, command)
        """
        now = time.time()

        # ===== 新增：比 6 退出检测（最高优先级）=====
        thumb_up = self._is_finger_extended(landmarks_3d, THUMB_TIP, THUMB_IP)  # 拇指用 IP 更准
        pinky_up = self._is_finger_extended(landmarks_3d, PINKY_TIP, PINKY_PIP)

        index_folded = not self._is_finger_extended(landmarks_3d, INDEX_TIP, INDEX_PIP)
        middle_folded = not self._is_finger_extended(landmarks_3d, MIDDLE_TIP, MIDDLE_PIP)
        ring_folded = not self._is_finger_extended(landmarks_3d, RING_TIP, RING_PIP)

        is_six = thumb_up and pinky_up and index_folded and middle_folded and ring_folded

        if is_six:
            if self.six_start_time is None:
                self.six_start_time = now
            elif (now - self.six_start_time) >= self.SIX_THRESHOLD:
                print(">>> ACTION: EXIT triggered by 'Six' gesture (👍+👇)")
                return "Command", "Six Gesture", "EXIT"
        else:
            self.six_start_time = None  # 重置计时

        # ===== 冷却检查（非退出类命令）=====
        cooldown_rem = max(0.0, (self.last_action_time + self.cooldown_duration) - now)
        if cooldown_rem > 0:
            return "Cooldown", "Wait...", ""

        # ===== 原有手势逻辑（OK、指针、挥手）=====
        index_up = self._is_finger_extended(landmarks_3d, INDEX_TIP, INDEX_PIP)
        middle_up = self._is_finger_extended(landmarks_3d, MIDDLE_TIP, MIDDLE_PIP)
        ring_up = self._is_finger_extended(landmarks_3d, RING_TIP, RING_PIP)

        thumb_tip = landmarks_3d[THUMB_TIP]
        index_tip = landmarks_3d[INDEX_TIP]

        # OK 手势
        dist_thumb_index = self._dist(thumb_tip, index_tip)
        if dist_thumb_index < 0.05 and middle_up and ring_up:
            self.last_action_time = now
            return "Command", "OK (Media)", "PLAY_PAUSE"

        # 指针模式
        if index_up and not middle_up:
            return "Pointer", "Pointing", "MOVE_MOUSE"

        # 挥手翻页
        is_palm_open = index_up and middle_up
        if is_palm_open:
            wrist_x = landmarks_3d[WRIST][0]
            self.wrist_history.append((now, wrist_x))

            if len(self.wrist_history) >= 2:
                t0, x0 = self.wrist_history[0]
                t_last, x_last = self.wrist_history[-1]
                dx = x_last - x0
                dt = t_last - t0

                if dt > 0.05:
                    speed = dx / dt
                    if speed < -0.4:
                        self.last_action_time = now
                        self.wrist_history.clear()
                        return "Command", "Wave Left", "NEXT_PAGE"
                    elif speed > 0.4:
                        self.last_action_time = now
                        self.wrist_history.clear()
                        return "Command", "Wave Right", "PREV_PAGE"
        else:
            self.wrist_history.clear()

        return "Neutral", "None", ""

    def get_cooldown(self):
        return max(0.0, (self.last_action_time + self.cooldown_duration) - time.time())