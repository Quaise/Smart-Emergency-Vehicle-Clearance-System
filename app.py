from flask import Flask, request, render_template, jsonify, send_from_directory
from werkzeug.utils import secure_filename
import os
import subprocess
from detection import process_video  # Your YOLO logic

app = Flask(__name__)

UPLOAD_FOLDER = 'static/uploads'
PROCESSED_FOLDER = 'static/processed'
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['PROCESSED_FOLDER'] = PROCESSED_FOLDER

# Ensure folders exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(PROCESSED_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    return render_template('index.html')  # index.html must be inside the "templates/" folder

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'video' not in request.files:
        return jsonify({'error': 'No video file part'}), 400

    file = request.files['video']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type'}), 400

    filename = secure_filename(file.filename)
    input_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(input_path)

    # Step 1: Run YOLO / OpenCV pipeline and save raw output
    raw_output_filename = f"processed_raw_{filename}"
    raw_output_path = os.path.join(app.config['PROCESSED_FOLDER'], raw_output_filename)

    try:
        process_video(input_path, raw_output_path)
    except Exception as e:
        return jsonify({'error': f"Detection failed: {str(e)}"}), 500

    # Step 2: Convert to MP4 using ffmpeg
    final_output_filename = f"processed_{os.path.splitext(filename)[0]}.mp4"
    final_output_path = os.path.join(app.config['PROCESSED_FOLDER'], final_output_filename)

    try:
        ffmpeg_cmd = [
            "ffmpeg", "-y",
            "-i", raw_output_path,
            "-vcodec", "libx264",
            "-preset", "fast",
            "-crf", "23",
            "-acodec", "aac",
            final_output_path
        ]
        subprocess.run(ffmpeg_cmd, check=True)
    except subprocess.CalledProcessError as e:
        return jsonify({'error': f"FFmpeg conversion failed: {str(e)}"}), 500

    if not os.path.exists(final_output_path):
        return jsonify({'error': 'Final processed file not found'}), 500

    return jsonify({'processed_video_url': f"/static/processed/{final_output_filename}"})

@app.route('/static/processed/<filename>')
def serve_processed_file(filename):
    return send_from_directory(app.config['PROCESSED_FOLDER'], filename)

if __name__ == '__main__':
    app.run(debug=True)
