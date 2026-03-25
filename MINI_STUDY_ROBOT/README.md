# AI-Powered Smart Study Assistant Robot

Python-based smart study assistant that runs locally on a webcam and uses OpenCV + MediaPipe to:

- detect face presence
- analyze posture
- detect distraction from looking away
- send text and optional voice alerts
- trigger break reminders
- expose runtime controls through a Flask API

## Project Structure

```text
MINI_STUDY_ROBOT/
|-- app.py
|-- requirements.txt
|-- README.md
`-- src/
    |-- __init__.py
    |-- api/
    |   |-- __init__.py
    |   |-- app_factory.py
    |   `-- routes.py
    |-- core/
    |   |-- __init__.py
    |   |-- config.py
    |   `-- logging_config.py
    |-- models/
    |   |-- __init__.py
    |   `-- detection.py
    |-- services/
    |   |-- __init__.py
    |   |-- alert_service.py
    |   |-- reminder_service.py
    |   `-- study_monitor.py
    `-- vision/
        |-- __init__.py
        |-- distraction_detector.py
        |-- face_detector.py
        |-- posture_detector.py
        `-- video_processor.py
`-- assets/
    `-- models/
        |-- face_landmarker.task
        `-- pose_landmarker_full.task
```

## Setup

1. Create and activate a virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Start the Flask server:

```bash
python app.py
```

## API Endpoints

- `GET /health` - health check
- `POST /monitor/start` - start webcam monitoring
- `POST /monitor/stop` - stop webcam monitoring
- `GET /monitor/status` - get current runtime state and latest metrics
- `GET /monitor/stream` - MJPEG annotated webcam stream

## Notes

- Voice alerts use `pyttsx3` when it is installed and available on the local machine.
- MediaPipe model assets are stored in `assets/models/` and are loaded by the Tasks API.
- The monitoring loop runs in a background thread so the Flask API remains responsive.
- Thresholds can be adjusted in `src/core/config.py`.
