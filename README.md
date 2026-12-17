# DJI Camera Calibration

Calibrate a DJI camera using video of a ChArUco board. The program opens a video picker, detects board corners in sampled frames, and saves `calibration.yaml` beside the selected video.

## Board definition

| Parameter | Value |
| --- | --- |
| Paper | 17 × 11 inches |
| Board | 350 × 250 mm |
| Squares | 7 columns × 5 rows |
| Square side | 50 mm |
| Marker side | 35 mm |
| Dictionary | `DICT_5X5_100` |
| Markers | 17, IDs 0–16 |
| ChArUco corners | 24 |

Use the verified, vector graphics board matching these parameters. The physical board must be printed at actual size; scaling it changes the calibration geometry. OpenCV board orientation and marker layout must match the printed board.

## Run

Requires Python 3.10 or later and a desktop environment with Tk support.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python calibrate.py
```

Select a video in the window. You can also pass its path directly:

```sh
python calibrate.py /path/to/video.mp4 --frame-interval 15
```

Record a sharp, well-lit video with the board visible at varied positions, distances, and tilts. The program inspects every 15th frame by default, retains frames with at least six detected ChArUco corners, and requires at least ten usable frames. It reports an error if the video cannot be read or too few usable frames are found.

The output includes image dimensions, camera matrix, distortion coefficients, RMS reprojection error, frame counts, and board metadata. Existing `calibration.yaml` beside the video is replaced. Calibration applies to the video's resolution and the camera mode used to record it; change of crop, zoom, stabilization, or resolution may require a separate calibration.
