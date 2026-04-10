import os
import json
import uuid
from datetime import datetime
from flask import Flask, request, jsonify
from flask_socketio import SocketIO, emit
from flask_cors import CORS


app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret!'
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet')


DATA_FILE = 'data.json'


def load_data():
    try:
        if not os.path.exists(DATA_FILE):
            return {}
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def save_data(data):
    try:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        socketio.emit('data_update', data)
        return True
    except Exception:
        return False


@app.route('/generate', methods=['GET'])
def generate_code():
    try:
        code = str(uuid.uuid4())[:10]
        data = load_data()
        # Always structure as { "records": [] }
        data[code] = {"records": []}
        if save_data(data):
            return jsonify({"c": code}), 201
        return "f", 500
    except Exception as e:
        print(f"Error in /generate: {e}")
        return "f", 500


@app.route('/update/<code>', methods=['POST'])
def update_data(code):
    try:
        data = load_data()
        if code not in data:
            return jsonify({"error": "Code not found"}), 404

        # Ensure this code has a "records" list
        if "records" not in data[code]:
            data[code] = {"records": []}

        request_data = request.get_json(silent=True) or {}
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        status_type = request_data.get("status")  # e.g. "P", "A"
        frame_time = request_data.get("frame_time", "0") # get frame time as string

        if status_type not in ["P", "A"]:
            status_type = "P"  # default

        new_record = {
            "status": status_type,
            "timestamp": current_time,
            "frame_time": frame_time
        }

        data[code]["records"].append(new_record)

        if save_data(data):
            return "s", 200
        return "f", 500
    except Exception as e:
        print(f"Error in /update/<code>: {e}")
        return jsonify({"error": "Internal error"}), 500


@app.route('/delete/<code>', methods=['DELETE'])
def delete_data(code):
    try:
        data = load_data()
        if code in data:
            del data[code]
            if save_data(data):
                return "s", 200
        return "f", 404
    except Exception as e:
        print(f"Error in /delete/<code>: {e}")
        return "f", 500


@app.route('/data/<code>', methods=['GET'])
def get_data_by_code(code):
    try:
        data = load_data()
        if code in data:
            # Return the data for this code, which includes the records
            return jsonify(data[code]), 200
        return "f", 404
    except Exception as e:
        print(f"Error in /data/<code>: {e}")
        return "f", 500


@app.route('/data', methods=['GET'])
def get_all_data():
    try:
        return jsonify(load_data()), 200
    except Exception as e:
        print(f"Error in /data: {e}")
        return "f", 500


@socketio.on('connect')
def handle_connect():
    try:
        print('Client connected')
        emit('data_update', load_data())
    except Exception as e:
        print(f"Error in connect: {e}")


@socketio.on('disconnect')
def handle_disconnect():
    print('Client disconnected')


if __name__ == '__main__':
    try:
        if not os.path.exists(DATA_FILE):
            with open(DATA_FILE, 'w', encoding='utf-8') as f:
                json.dump({}, f, indent=4)
        socketio.run(app, host='0.0.0.0', port=5000)
    except Exception as e:
        print(f"Error starting server: {e}")