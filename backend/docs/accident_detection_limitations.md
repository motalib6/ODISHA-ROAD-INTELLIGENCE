# Road Accident Candidate Detection — Baseline Limitations & Design Safeguards

## 1. Core Safety Principle
- **No single-frame proof**: A single YOLOv8 detection or a normal vehicle stop is **never** treated as proof of an accident.
- **Human-in-the-loop required**: Every candidate emitted by `accident_detection_service` has `verification_status="PENDING"` and `verification_required=True`. Automated emergency dispatch is strictly prohibited without human operator verification.

## 2. Baseline Technical Limitations
1. **Pixel-Space Kinematics (No Metric Calibration)**
   - Vehicle speed (`px/s`), acceleration/deceleration (`px/s^2`), and proximity are computed in 2D image pixel space rather than real-world meters/km/h.
   - Perspective distortion means vehicles closer to the camera appear to move faster in pixels than distant vehicles.
   - Thresholds (`sudden_decel_threshold_px_s2`, `disruption_radius_px`, etc.) are heuristic defaults and may require per-camera tuning.

2. **Uncalibrated Confidence Scores**
   - `confidence_score` (`0.05..0.95`) is a heuristic multi-signal score combining kinematic and spatial triggers.
   - It is **not** a statistically calibrated probability of a real-world collision.

3. **Tracking & Detection Limitations (YOLOv8n + ByteTrack)**
   - **Occlusions**: Heavy traffic, large trucks/buses, or roadside structures can occlude vehicles and break ByteTrack IDs (`ID switches`), which can mask a collision or create false deceleration artifacts.
   - **Environmental conditions**: Nighttime glare, heavy monsoon rain, fog, or low-resolution CCTV feeds degrade YOLOv8 detection recall and bounding-box stability.
   - **Class coverage**: Only COCO classes `car (2)`, `motorcycle (3)`, `bus (5)`, and `truck (7)` are tracked; pedestrians, bicycles, animals, and auto-rickshaws (unless mapped to car/motorcycle) are not explicitly modeled.

4. **Static Camera Assumption**
   - The kinematic analyzer assumes a fixed/static roadside CCTV camera. Pan-tilt-zoom (PTZ) camera motion or camera shake introduces apparent velocity across all bounding boxes.

5. **No Audio or Impact Sensor Fusion**
   - Analysis is purely visual/temporal; acoustic crash signatures, airbag telemetry, or inductive loop sensors are not integrated in this baseline.
