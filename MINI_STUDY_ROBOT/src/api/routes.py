from flask import Flask, Response, jsonify, render_template, request

from src.services.study_monitor import StudyMonitor


def register_routes(app: Flask, study_monitor: StudyMonitor) -> None:
    @app.get("/")
    def dashboard() -> str:
        return render_template("index.html")

    @app.get("/health")
    def health() -> Response:
        return jsonify({"status": "ok"})

    @app.post("/monitor/start")
    def start_monitor() -> Response:
        payload = request.get_json(silent=True) or {}
        try:
            camera_index = int(payload.get("camera_index", 0))
        except (TypeError, ValueError):
            return (
                jsonify(
                    {
                        "success": False,
                        "message": "camera_index must be a valid integer.",
                    }
                ),
                400,
            )

        success, message = study_monitor.start(camera_index=camera_index)
        status_code = 200 if success else 400
        return jsonify({"success": success, "message": message}), status_code

    @app.post("/monitor/stop")
    def stop_monitor() -> Response:
        success, message = study_monitor.stop()
        status_code = 200 if success else 400
        return jsonify({"success": success, "message": message}), status_code

    @app.get("/monitor/status")
    def monitor_status() -> Response:
        return jsonify(study_monitor.get_status())

    @app.get("/monitor/stream")
    def monitor_stream() -> Response:
        return Response(
            study_monitor.frame_generator(),
            mimetype="multipart/x-mixed-replace; boundary=frame",
        )
