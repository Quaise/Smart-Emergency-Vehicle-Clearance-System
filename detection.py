import cv2
import numpy as np
from ultralytics import YOLO

# Load YOLO models
vehicle_model = YOLO('vehicle.pt')
plate_model = YOLO('plate.pt')

def draw_transparent_polygon(frame, points, color=(0, 255, 0), alpha=0.3):
    overlay = frame.copy()
    cv2.fillPoly(overlay, [points], color)
    return cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0)

def point_inside_polygon(point, polygon):
    return cv2.pointPolygonTest(polygon.astype(np.int32), point, False) >= 0

def bbox_contains(bbox1, bbox2):
    return (bbox1[0] <= bbox2[0] and bbox1[1] <= bbox2[1] and
            bbox1[2] >= bbox2[2] and bbox1[3] >= bbox2[3])

def process_video(input_path, output_path):
    print(f"[INFO] Processing video: {input_path}")

    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        print("[ERROR] Could not open input video.")
        return

    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    # If FPS is zero (some videos), default to ~30
    if fps <= 0:
        fps = 30.0

    # Try an MP4-friendly codec; if you have trouble, install ffmpeg or change to XVID + .avi
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    # Define ROI polygon
    roi_points = np.array([
        [int(width * 0.35), int(height * 0.45)],
        [int(width * 0.47), int(height * 0.45)],
        [width, height],
        [0, height]
    ])

    frame_count = 0

    while True:
        ret, frame = cap.read()
        if not ret or frame is None:
            print("[INFO] No more frames to read or frame is None.")
            break

        frame_count += 1
        roi_color = (0, 255, 0)

        try:
            # Perform detection
            vehicle_results = vehicle_model(frame)
            plate_results = plate_model(frame)

            # Grab first results from each
            vehicle_results = vehicle_results[0] if vehicle_results else None
            plate_results = plate_results[0] if plate_results else None

            # If detection is successful, parse bounding boxes
            if vehicle_results and vehicle_results.boxes:
                vehicle_boxes = vehicle_results.boxes.xyxy.cpu().numpy()
            else:
                vehicle_boxes = []

            if plate_results and plate_results.boxes:
                plate_boxes = plate_results.boxes.xyxy.cpu().numpy()
            else:
                plate_boxes = []

            # Process bounding boxes
            for vbox in vehicle_boxes:
                vx1, vy1, vx2, vy2 = map(int, vbox)
                vehicle_rect = (vx1, vy1, vx2, vy2)

                # Find a matched plate
                matched_plate = None
                for pbox in plate_boxes:
                    px1, py1, px2, py2 = map(int, pbox)
                    plate_rect = (px1, py1, px2, py2)

                    if bbox_contains(vehicle_rect, plate_rect):
                        matched_plate = plate_rect
                        break

                # If we found a plate inside vehicle
                if matched_plate:
                    bottom_center = (int((vx1 + vx2) / 2), vy2)
                    # Check if bottom center is inside ROI polygon
                    if point_inside_polygon(bottom_center, roi_points):
                        roi_color = (0, 0, 255)  # Turn ROI red

                    # Draw bounding box for vehicle
                    cv2.rectangle(frame, (vx1, vy1), (vx2, vy2), (255, 255, 0), 2)
                    # Mark the bottom center
                    cv2.circle(frame, bottom_center, 5, (0, 0, 255), -1)

        except Exception as e:
            print(f"[ERROR] Exception during detection: {e}")
            continue

        # Draw the ROI with the updated color
        frame = draw_transparent_polygon(frame, roi_points, color=roi_color, alpha=0.3)
        cv2.polylines(frame, [roi_points], isClosed=True, color=roi_color, thickness=2)

        # Write frame to output video
        out.write(frame)

    print(f"[INFO] Processed {frame_count} frames. Output saved to: {output_path}")
    cap.release()
    out.release()
