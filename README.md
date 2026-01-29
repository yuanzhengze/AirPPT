# AirPPT - Gesture Controlled Presentation System

AirPPT is a contactless presentation control system powered by computer vision. It allows you to control your mouse cursor and presentation slides using simple hand gestures, eliminating the need for a physical clicker or mouse.

## ✨ Features

*   **Air Mouse Control**: Move the cursor by simply pointing your index finger (☝️).
*   **Gesture Commands**:
    *   **Play/Pause**: "OK" sign (👌) to toggle media playback.
    *   **Next Page**: Wave left (👋) to advance slides.
    *   **Exit**: "666" gesture (🤙) (Thumb + Pinky) held for 1 second to quit.
*   **Visual Feedback**:
    *   **Real-time HUD**: Displays current mode, gesture status, FPS, and lighting info.
    *   **Skeleton Tracking**: Visualizes hand landmarks on the camera feed.
    *   **On-Screen Display (OSD)**: Large, unobtrusive text overlay for mode changes.
*   **Adaptive Smoothness**: Smart cursor smoothing algorithm reduces jitter while maintaining responsiveness.
*   **Low Light Warning**: Detects poor lighting conditions and warns the user.

## 🛠️ Tech Stack

*   **Python 3.10+**
*   **OpenCV**: Video capture and image processing.
*   **MediaPipe**: High-performance hand tracking and landmark detection.
*   **PyAutoGUI**: System-level mouse and keyboard control.
*   **Tkinter**: For the transparent OSD overlay.

## 🚀 Getting Started

### Prerequisites

Ensure you have Python installed. Then install the required dependencies:

```bash
pip install opencv-python mediapipe pyautogui numpy
```

### Model File

The project requires the `hand_landmarker.task` model file in the root directory. This file is included in the repository.

### Running the App

Simply run the `main.py` script:

```bash
python main.py
```

## 🎮 Controls & Interactions

### Hand Gestures

| Gesture | Action | Description |
| :--- | :--- | :--- |
| **Pointer Mode** (☝️) | Move Mouse | Extend **Index finger**. Fold others. |
| **Command: Play/Pause** (👌) | `Space` Key | **Thumb + Index** pinch (OK sign). Middle/Ring extended. |
| **Command: Next Page** (👋) | `Right` Arrow | **Open Palm**, wave hand quickly to the **Left**. |
| **Command: Exit** (🤙) | Quit App | **Thumb + Pinky** extended. Hold for 1 second. |

### Keyboard Shortcuts (Focus on Camera Window)

*   `q` / `ESC`: Quit application
*   `h`: Toggle help text
*   `p`: Pause/Resume backend logic
*   `r`: Toggle Active Region box
*   `+` / `-`: Adjust Active Region size
*   `[` / `]`: Adjust Low-light threshold

## 📝 License

This project is open source. Feel free to modify and distribute.
