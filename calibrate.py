"""Select a DJI video and calibrate its camera with the specified ChArUco board."""
from pathlib import Path
import argparse
import sys
import tkinter as tk
from tkinter import filedialog

import cv2
import numpy as np
import yaml

SQUARES = (7, 5)
SQUARE_M = 0.050
MARKER_M = 0.035
MIN_CORNERS = 6
MIN_FRAMES = 10


def make_board():
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_5X5_100)
    board = cv2.aruco.CharucoBoard(SQUARES, SQUARE_M, MARKER_M, dictionary)
    if len(board.getIds()) != 17 or len(board.getChessboardCorners()) != 24:
        raise RuntimeError("Unexpected ChArUco board geometry")
    return board


def select_video():
    root = tk.Tk()
    root.withdraw()
    try:
        return filedialog.askopenfilename(title="Select DJI calibration video", filetypes=[("Video files", "*.mp4 *.mov *.avi *.mkv"), ("All files", "*.*")])
    finally:
        root.destroy()


def collect_frames(video, board, interval):
    capture = cv2.VideoCapture(str(video))
    if not capture.isOpened():
        raise ValueError(f"Cannot open video: {video}")
    detector = cv2.aruco.CharucoDetector(board)
    corners, ids = [], []
    image_size = None
    frame_no = 0
    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            if frame_no % interval == 0:
                height, width = frame.shape[:2]
                if image_size is None:
                    image_size = (width, height)
                elif image_size != (width, height):
                    raise ValueError("Video frame size changed")
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                found_corners, found_ids, _, _ = detector.detectBoard(gray)
                if found_ids is not None and len(found_ids) >= MIN_CORNERS:
                    corners.append(found_corners)
                    ids.append(found_ids)
            frame_no += 1
    finally:
        capture.release()
    if frame_no == 0:
        raise ValueError("Video contains no readable frames")
    if len(corners) < MIN_FRAMES:
        raise ValueError(f"Only {len(corners)} usable frames; need at least {MIN_FRAMES}. Film the board from more positions and angles.")
    return corners, ids, image_size, frame_no


def calibrate(video, interval):
    board = make_board()
    corners, ids, image_size, total = collect_frames(video, board, interval)
    rms, matrix, distortion, _, _ = cv2.aruco.calibrateCameraCharuco(corners, ids, board, image_size, None, None)
    if not np.isfinite(rms) or not np.all(np.isfinite(matrix)) or not np.all(np.isfinite(distortion)):
        raise ValueError("Calibration produced nonfinite values")
    output = video.with_name("calibration.yaml")
    data = {
        "image_width": image_size[0], "image_height": image_size[1],
        "camera_matrix": {"rows": 3, "cols": 3, "data": matrix.ravel().tolist()},
        "distortion_model": "plumb_bob",
        "distortion_coefficients": {"rows": 1, "cols": distortion.size, "data": distortion.ravel().tolist()},
        "reprojection_error_px": float(rms), "usable_frames": len(corners), "total_frames": total,
        "board": {"squares_x": 7, "squares_y": 5, "square_size_m": SQUARE_M, "marker_size_m": MARKER_M, "dictionary": "DICT_5X5_100"},
    }
    with output.open("w", encoding="utf-8") as stream:
        yaml.safe_dump(data, stream, sort_keys=False)
    return output, rms, len(corners)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", nargs="?", type=Path, help="Video path; opens a file picker if omitted")
    parser.add_argument("--frame-interval", type=int, default=15, help="Inspect every Nth frame (default: 15)")
    args = parser.parse_args()
    if args.frame_interval < 1:
        parser.error("--frame-interval must be positive")
    path = args.video or select_video()
    if not path:
        print("No video selected.")
        return 1
    try:
        output, rms, count = calibrate(Path(path), args.frame_interval)
    except (ValueError, cv2.error, OSError) as exc:
        print(f"Calibration failed: {exc}", file=sys.stderr)
        return 1
    print(f"Saved {output} from {count} frames (RMS reprojection error: {rms:.3f} px)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
