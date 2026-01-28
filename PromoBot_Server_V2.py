from flask import Flask, request, jsonify, render_template_string
import socket, threading, time
from datetime import datetime
import json
import os

TCP_HOST = "0.0.0.0"
TCP_PORT = 8080
FLASK_HOST = "0.0.0.0"
FLASK_PORT = 4040

Client_Socket = None
Rover_Status = "Offline"
Current_Path = []
Original_Path = []
Current_Step_Index = 0
Path_Active = False
Is_Returning = False
Turn_In_Progress = False
Auto_Loop = False
Obstacle_Detected = False
Stop_Requested = False
Waiting_For_Turn = False
Partial_Step_Progress = 0.0
Events_Log = []
LOG_FILE = "events_log.json"

app = Flask(__name__)

def load_events():
    global Events_Log
    if os.path.exists(LOG_FILE):
        try:
            with open(LOG_FILE, 'r') as f:
                Events_Log = json.load(f)
        except:
            Events_Log = []
    else:
        Events_Log = []

def save_events():
    with open(LOG_FILE, 'w') as f:
        json.dump(Events_Log, f, indent=2)

def add_event(importance, name, description):
    now = datetime.now()
    event = {
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "importance": importance,
        "name": name,
        "description": description
    }
    Events_Log.append(event)
    save_events()
    print(f"[EVENT] {importance} - {name}: {description}")

INDEX_HTML = """
<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>PromoBot Control</title>
    <style>
        :root {
            --radius: 12px;
            --card-pad: 20px;
            --bg-a: #f5f7fa;
            --bg-b: #e4e9f0;
            --bg-c: #d3dce8;
            --panel: #ffffff;
            --text-color: #1a202c;
            --muted: #718096;
            --accent: #667eea;
            --accent-2: #764ba2;
            --glass: rgba(102, 126, 234, 0.08);
            --dpad-color: #667eea;
            --dpad-hover: #5a67d8;
            --dpad-disabled: rgba(102, 126, 234, 0.3);
        }

        [data-theme="dark"] {
            --bg-a: #0f0f23;
            --bg-b: #1a1a2e;
            --bg-c: #16213e;
            --panel: #1a1a2e;
            --text-color: #e2e8f0;
            --muted: #a0aec0;
            --accent: #667eea;
            --accent-2: #764ba2;
            --glass: rgba(102, 126, 234, 0.12);
            --dpad-color: #667eea;
            --dpad-hover: #5a67d8;
            --dpad-disabled: rgba(102, 126, 234, 0.3);
        }

        * { box-sizing: border-box; margin: 0; padding: 0; }
        
        html, body {
            height: 100%;
            font-family: "Segoe UI", Tahoma, Arial;
            color: var(--text-color);
            overflow: hidden;
            background: linear-gradient(90deg, var(--bg-a), var(--bg-b), var(--bg-c));
        }

        .app { height: 100vh; display: flex; }

        .nav {
            width: 260px;
            background: var(--panel);
            display: flex;
            flex-direction: column;
            padding: 24px 24px;
            box-sizing: border-box;
            box-shadow: 2px 0 18px rgba(0, 0, 0, 0.3);
            border-radius: 0 12px 12px 0;
            position: relative;
            transition: width 0.25s ease;
        }

        .nav.collapsed { width: 72px; padding: 24px 8px; }

        .brand {
            display: flex;
            align-items: center;
            gap: 12px;
            padding-bottom: 12px;
            margin-bottom: 12px;
            border-bottom: 1px solid var(--glass);
            transition: padding 0.25s ease;
        }

        .logo {
            width: 46px;
            height: 46px;
            border-radius: 10px;
            display: flex;
            align-items: center;
            justify-content: center;
            background: linear-gradient(135deg, var(--accent), #0047c2);
            font-size: 20px;
            font-weight: bold;
            transition: opacity 0.2s ease;
        }

        .nav.collapsed .logo { opacity: 0; pointer-events: none; }

        .brand h1, .brand p { transition: opacity 0.2s ease; }
        .nav.collapsed .brand h1, .nav.collapsed .brand p { opacity: 0; pointer-events: none; }

        .nav .btn {
            background: transparent;
            padding: 10px 12px;
            border-radius: 10px;
            margin-bottom: 12px;
            border: none;
            font-size: 15px;
            text-align: left;
            cursor: pointer;
            transition: background 0.2s, color 0.2s;
            color: var(--text-color);
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .nav.collapsed .btn { justify-content: center; }
        .nav.collapsed .btn span { display: none; }

        .btn:hover { background: var(--glass); }
        .btn.active { background: var(--accent); color: white; box-shadow: 0 6px 18px rgba(58, 122, 254, 0.3); }

        .nav-footer {
            position: absolute;
            bottom: 10px;
            left: 0;
            width: 100%;
            padding: 6px 10px;
            font-size: 13px;
            color: var(--muted);
            text-align: left;
            transition: opacity 0.2s ease;
        }

        .nav.collapsed .nav-footer { opacity: 0; pointer-events: none; }

        .toggle-btn {
            position: absolute;
            top: 31px;
            right: 10px;
            background: var(--glass);
            border: none;
            border-radius: 8px;
            color: var(--text-color);
            font-size: 16px;
            cursor: pointer;
            padding: 6px 8px;
            transition: background 0.2s, transform 0.2s, left 0.25s ease, right 0.25s ease;
            z-index: 10;
        }

        .nav.collapsed .toggle-btn { right: auto; left: 50%; transform: translateX(-50%); }
        .toggle-btn:hover { background: rgba(0, 0, 0, 0.08); }
        .toggle-btn:active { transform: scale(0.98); }

        .main {
            flex: 1;
            padding: 28px;
            display: grid;
            place-items: center;
            gap: 18px;
            overflow-y: auto;
        }

        .card {
            background: var(--glass);
            border-radius: var(--radius);
            padding: var(--card-pad);
            box-shadow: 0 8px 30px rgba(2, 6, 23, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.02);
            text-align: center;
            width: 100%;
            max-width: 900px;
        }

        button {
            padding: 12px 20px;
            border-radius: 10px;
            background: linear-gradient(135deg, var(--accent), var(--accent-2));
            border: none;
            color: white;
            font-weight: 700;
            font-size: 14px;
            cursor: pointer;
            transition: all 0.3s ease;
            box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
        }

        button:hover { 
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4);
        }

        button:active {
            transform: translateY(0);
        }

        .status-panel {
            display: flex;
            justify-content: center;
            gap: 40px;
            margin-top: 20px;
            flex-wrap: wrap;
        }

        .status-block {
            background: var(--panel);
            padding: 20px;
            border-radius: 12px;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
            min-width: 200px;
        }

        .badge {
            display: inline-block;
            padding: 8px 16px;
            border-radius: 8px;
            font-weight: 700;
            font-size: 16px;
        }

        .badge.offline { background: linear-gradient(90deg, #960505, #c62828); color: white; }
        .badge.online { background: linear-gradient(90deg, #1b5e20, #2e7d32); color: white; }
        .badge.idle { background: linear-gradient(90deg, #f57f17, #fbc02d); color: white; }
        .badge.working { background: linear-gradient(90deg, #1b5e20, #2e7d32); color: white; }
        .badge.object-detected { background: linear-gradient(90deg, #b71c1c, #d32f2f); color: white; }

        .control-panel {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 60px;
            align-items: center;
            max-width: 900px;
            margin: 0 auto;
        }

        .sliders {
            width: 100%;
            max-width: 350px;
            display: flex;
            flex-direction: column;
            gap: 30px;
        }

        .slider-card {
            background: var(--panel);
            border: 2px solid var(--glass);
            border-radius: 16px;
            padding: 24px;
            box-shadow: 0 4px 20px rgba(102, 126, 234, 0.15);
            transition: all 0.3s ease;
        }

        .slider-card:hover {
            border-color: var(--accent);
            box-shadow: 0 8px 30px rgba(102, 126, 234, 0.25);
            transform: translateY(-2px);
        }

        .slider-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 18px;
            font-weight: 700;
            font-size: 15px;
            color: var(--text-color);
        }

        .slider-badge {
            background: linear-gradient(135deg, var(--accent), var(--accent-2));
            color: white;
            padding: 6px 14px;
            border-radius: 20px;
            font-size: 14px;
            font-weight: 700;
            min-width: 70px;
            text-align: center;
            box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
        }

        input[type="range"] {
            width: 100%;
            height: 10px;
            border-radius: 8px;
            background: var(--glass);
            outline: none;
            -webkit-appearance: none;
            position: relative;
            cursor: pointer;
        }

        input[type="range"]::-webkit-slider-thumb {
            -webkit-appearance: none;
            width: 24px;
            height: 24px;
            border-radius: 50%;
            background: linear-gradient(135deg, var(--accent), var(--accent-2));
            cursor: pointer;
            box-shadow: 0 3px 12px rgba(102, 126, 234, 0.4);
            transition: all 0.2s ease;
        }

        input[type="range"]::-webkit-slider-thumb:hover {
            transform: scale(1.15);
            box-shadow: 0 4px 16px rgba(102, 126, 234, 0.6);
        }

        input[type="range"]::-moz-range-thumb {
            width: 24px;
            height: 24px;
            border-radius: 50%;
            background: linear-gradient(135deg, var(--accent), var(--accent-2));
            cursor: pointer;
            border: none;
            box-shadow: 0 3px 12px rgba(102, 126, 234, 0.4);
            transition: all 0.2s ease;
        }

        input[type="range"]::-moz-range-thumb:hover {
            transform: scale(1.15);
            box-shadow: 0 4px 16px rgba(102, 126, 234, 0.6);
        }

        .dpad {
            display: grid;
            grid-template-columns: 90px 90px 90px;
            grid-template-rows: 90px 90px 90px;
            gap: 14px;
            justify-content: center;
        }

        .dpad-btn {
            width: 85px;
            height: 85px;
            font-size: 32px;
            background: linear-gradient(135deg, var(--dpad-color), var(--accent-2));
            color: white;
            border: none;
            border-radius: 18px;
            cursor: pointer;
            transition: all 0.2s ease;
            box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: bold;
            position: relative;
            overflow: hidden;
        }

        .dpad-btn::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: linear-gradient(135deg, rgba(255,255,255,0.2), transparent);
            opacity: 0;
            transition: opacity 0.3s ease;
        }

        .dpad-btn:hover::before {
            opacity: 1;
        }

        .dpad-btn:hover { 
            transform: translateY(-4px) scale(1.05);
            box-shadow: 0 8px 25px rgba(102, 126, 234, 0.5);
        }
        
        .dpad-btn:active { 
            transform: translateY(-1px) scale(0.98);
            box-shadow: 0 3px 10px rgba(102, 126, 234, 0.4);
        }
        
        .dpad-btn:disabled { 
            background: var(--dpad-disabled);
            cursor: not-allowed;
            box-shadow: none;
        }

        .dpad-btn:disabled::before {
            display: none;
        }

        .dpad .up { grid-column: 2; grid-row: 1; }
        .dpad .left { grid-column: 1; grid-row: 2; }
        .dpad .center { grid-column: 2; grid-row: 2; }
        .dpad .right { grid-column: 3; grid-row: 2; }
        .dpad .down { grid-column: 2; grid-row: 3; }

        .path-container {
            display: grid;
            grid-template-columns: 300px 1fr;
            gap: 30px;
            margin-top: 25px;
            align-items: start;
        }

        .path-input {
            background: var(--panel);
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
        }

        .path-input label {
            display: block;
            font-weight: 600;
            margin-bottom: 8px;
        }

        .path-input select,
        .path-input input {
            width: 100%;
            padding: 10px;
            border-radius: 8px;
            border: 1px solid var(--glass);
            font-size: 15px;
            margin-bottom: 12px;
            background: var(--bg-b);
            color: var(--text-color);
        }

        .path-list {
            background: var(--panel);
            border-radius: 10px;
            padding: 16px;
            max-height: 400px;
            overflow-y: auto;
        }

        .path-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 12px;
            margin-bottom: 8px;
            background: var(--glass);
            border-radius: 8px;
        }

        .path-item-text {
            flex: 1;
            font-weight: 600;
        }

        .delete-btn {
            background: #d32f2f;
            color: white;
            padding: 6px 12px;
            border-radius: 6px;
            border: none;
            cursor: pointer;
            font-size: 12px;
        }

        .delete-btn:hover { background: #b71c1c; }

        .events-wrapper {
            margin-top: 20px;
            max-height: 400px;
            overflow-y: auto;
            border: 1px solid var(--glass);
            border-radius: 8px;
            background: var(--panel);
        }

        #event-table {
            width: 100%;
            border-collapse: collapse;
        }

        #event-table th,
        #event-table td {
            padding: 12px;
            border-bottom: 1px solid var(--glass);
            text-align: left;
            font-size: 14px;
        }

        #event-table thead th {
            position: sticky;
            top: 0;
            background: var(--panel);
            z-index: 2;
            font-weight: 700;
        }

        .importance-high { background: #d32f2f; color: white; font-weight: 700; text-align: center; border-radius: 4px; }
        .importance-medium { background: #fbc02d; color: #000; font-weight: 600; text-align: center; border-radius: 4px; }
        .importance-low { background: #388e3c; color: white; font-weight: 600; text-align: center; border-radius: 4px; }

        .global-stop-btn {
            position: fixed;
            bottom: 24px;
            right: 24px;
            width: 60px;
            height: 60px;
            border-radius: 16px;
            background: linear-gradient(135deg, #d32f2f, #b71c1c);
            color: white;
            font-size: 12px;
            font-weight: 700;
            border: none;
            cursor: pointer;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
            transition: transform 0.2s ease;
            z-index: 2000;
            display: flex;
            align-items: center;
            justify-content: center;
        }

        .global-stop-btn:hover { transform: scale(1.08); }

        #notification-container {
            position: fixed;
            top: 20px;
            left: 50%;
            transform: translateX(-50%);
            z-index: 3000;
            display: flex;
            flex-direction: column;
            gap: 12px;
            align-items: center;
            pointer-events: none;
        }

        .notification {
            background: var(--text-color);
            color: var(--panel);
            padding: 12px 20px;
            border-radius: 12px;
            box-shadow: 0 6px 18px rgba(0, 0, 0, 0.25);
            font-size: 15px;
            font-weight: 600;
            opacity: 0;
            transform: translateY(-20px);
            animation: slideDown 0.4s forwards, fadeOut 0.5s ease 3s forwards;
            min-width: 220px;
            text-align: center;
        }

        @keyframes slideDown { to { opacity: 1; transform: translateY(0); } }
        @keyframes fadeOut { to { opacity: 0; transform: translateY(-20px); } }

        .circle-btn {
            width: 50px;
            height: 50px;
            border-radius: 50%;
            background: linear-gradient(135deg, var(--accent), var(--accent-2));
            display: flex;
            justify-content: center;
            align-items: center;
            font-size: 22px;
            color: white;
            cursor: pointer;
            transition: all 0.3s ease;
            border: none;
            box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
        }

        .circle-btn:hover { 
            transform: scale(1.1);
            box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4);
        }

        .floating-settings {
            position: fixed;
            top: 20px;
            right: 20px;
            display: flex;
            flex-direction: column;
            gap: 10px;
            z-index: 1000;
        }

        .extra-btns {
            display: flex;
            flex-direction: column;
            gap: 10px;
            opacity: 0;
            transform: scale(.8);
            pointer-events: none;
            transition: .3s;
        }

        .floating-settings.active .extra-btns {
            opacity: 1;
            transform: scale(1);
            pointer-events: auto;
        }

        .action-buttons {
            display: flex;
            gap: 12px;
            margin-top: 16px;
            justify-content: center;
        }

        .btn-warning { 
            background: linear-gradient(135deg, #f59e0b, #d97706);
            box-shadow: 0 4px 15px rgba(245, 158, 11, 0.3);
        }
        .btn-warning:hover { 
            box-shadow: 0 6px 20px rgba(245, 158, 11, 0.4);
        }
        .btn-danger { 
            background: linear-gradient(135deg, #dc2626, #b91c1c);
            box-shadow: 0 4px 15px rgba(220, 38, 38, 0.3);
        }
        .btn-danger:hover { 
            box-shadow: 0 6px 20px rgba(220, 38, 38, 0.4);
        }

        .path-status-panel {
            background: var(--panel);
            border-radius: 12px;
            padding: 20px;
            margin-top: 20px;
            box-shadow: 0 8px 24px rgba(2, 6, 23, 0.35);
            border: 1px solid var(--glass);
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }
        .path-status-panel:hover {
            transform: translateY(-2px);
            box-shadow: 0 12px 30px rgba(2, 6, 23, 0.45);
        }

        .status-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 12px;
            margin-bottom: 8px;
            background: var(--glass);
            border-radius: 8px;
        }

        .status-label {
            font-weight: 600;
            color: var(--muted);
        }

        .status-value {
            font-weight: 700;
            color: var(--accent);
        }

        .path-progress-bar {
            background: var(--glass);
            border-radius: 8px;
            height: 30px;
            margin-top: 12px;
            overflow: hidden;
            position: relative;
        }

        .path-progress-fill {
            background: linear-gradient(90deg, var(--accent), var(--accent-2));
            height: 100%;
            transition: width 0.3s ease;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-weight: 700;
            font-size: 14px;
        }
        .switch {
            position: relative;
            display: inline-block;
            width: 50px;
            height: 28px;
            margin-left: 10px;
        }

        .switch input {
            opacity: 0;
            width: 0;
            height: 0;
        }

        .slider {
            position: absolute;
            cursor: pointer;
            top: 0; left: 0; right: 0; bottom: 0;
            background: var(--muted);
            transition: .4s;
            border-radius: 28px;
        }

        .slider:before {
            position: absolute;
            content: "";
            height: 22px;
            width: 22px;
            left: 3px;
            bottom: 3px;
            background: white;
            transition: .4s;
            border-radius: 50%;
            box-shadow: 0 2px 6px rgba(0,0,0,0.2);
        }

        input:checked + .slider {
            background: linear-gradient(135deg, var(--accent), var(--accent-2));
        }

        input:checked + .slider:before {
            transform: translateX(22px);
        }

        .switch-label {
            font-weight: 600;
            margin-right: 8px;
        }
        
        .switch-wrapper {
            display: flex;
            justify-content: center;
            align-items: center;
            gap: 12px;
            margin-top: 16px;
            margin-bottom: 8px;
        }
    </style>
</head>

<body data-theme="dark">
    <div id="notification-container"></div>
    
    <div class="app">
        <aside class="nav" id="sidebar">
            <button class="toggle-btn" aria-label="Toggle sidebar" onclick="toggleNav()">«</button>
            
            <div class="brand">
                <div class="logo">🤖</div>
                <div>
                    <h1 style="margin:0;font-size:18px;">PromoBot</h1>
                    <p style="margin:0;font-size:12px;color:var(--muted);">Control Panel</p>
                </div>
            </div>

            <button class="btn active" id="nav-status" onclick="show('status')">📊 <span>Status</span></button>
            <button class="btn" id="nav-manual" onclick="show('manual')">🎮 <span>Manual</span></button>
            <button class="btn" id="nav-path" onclick="show('path')">🗺️ <span>Path Registry</span></button>
            <button class="btn" id="nav-events" onclick="show('events')">📡 <span>Events</span></button>
            
            <div class="nav-footer">
                📅 <span id="date">--</span><br>
                🕐 Local Time: <span id="clock">--:--</span>
            </div>
        </aside>

        <main class="main">
            <section id="page-status" class="card">
                <h2>📊 Rover Status</h2>
                <div class="status-panel">
                    <div class="status-block">
                        <h3 style="margin-bottom: 12px;">Connection</h3>
                        <div id="status-connection" class="badge offline">Offline</div>
                    </div>
                    <div class="status-block">
                        <h3 style="margin-bottom: 12px;">Current Action</h3>
                        <div id="rover-action" class="badge offline">Unknown</div>
                    </div>
                </div>
                <button onclick="refreshStatus()" style="margin-top: 20px;">🔄 Refresh Status</button>
            </section>

            <section id="page-manual" class="card" style="display:none;">
                <h2>🎮 Manual Control</h2>
                
                <div class="control-panel">
                    <div class="dpad">
                        <button class="dpad-btn up" data-action="Forward">▲</button>
                        <button class="dpad-btn left" data-action="Left">◄</button>
                        <button class="dpad-btn center" disabled></button>
                        <button class="dpad-btn right" data-action="Right">►</button>
                        <button class="dpad-btn down" data-action="Backward">▼</button>
                    </div>

                    <div class="sliders">
                        <div class="slider-card">
                            <div class="slider-header">
                                <span>📏 Distance</span>
                                <span id="distance-value" class="slider-badge">0 cm</span>
                            </div>
                            <input type="range" id="distance-slider" min="0" max="5" step="1" value="0">
                        </div>

                        <div class="slider-card">
                            <div class="slider-header">
                                <span>🧭 Angle</span>
                                <span id="angle-value" class="slider-badge">0°</span>
                            </div>
                            <input type="range" id="angle-slider" min="0" max="180" step="1" value="0">
                        </div>
                    </div>
                </div>
            </section>

            <section id="page-path" class="card" style="display:none;">
                <h2>🗺️ Path Registry</h2>
                
                <div class="path-container">
                    <div class="path-input">
                        <label>Movement Type</label>
                        <select id="movement-type">
                            <option value="forward">Forward</option>
                            <option value="backward">Backward</option>
                            <option value="rotate_cw">Rotate CW</option>
                            <option value="rotate_ccw">Rotate CCW</option>
                        </select>

                        <label id="value-label">Distance (cm) or Angle (Degree)</label>
                        <input type="number" id="movement-value" min="0" placeholder="Enter value">

                        <div class="switch-wrapper">
                            <label class="switch-label">🔁 Auto-Loop</label>
                            <label class="switch">
                                <input type="checkbox" id="auto-loop-toggle">
                                <span class="slider round"></span>
                            </label>
                        </div>

                        <button onclick="addPathStep()" style="width: 100%; margin-top: 8px;">💾 Add Step</button>
                    </div>

                    <div>
                        <div style="display: flex; gap: 12px; margin-bottom: 16px;">
                            <button onclick="uploadPath()" style="flex: 1;">⬆️ Upload & Start Path</button>
                            <button class="btn-warning" onclick="clearAllSteps()" style="flex: 1;">🗑️ Clear All</button>
                        </div>
                        
                        <div class="path-list" id="path-list">
                            <p style="color: var(--muted); text-align: center;">No steps added yet</p>
                        </div>
                    </div>
                </div>

                <div class="path-status-panel" id="path-status-panel" style="display:none;">
                    <h3 style="margin-bottom: 16px;">🔍 Live Path Status</h3>

                    <div class="status-row">
                        <span class="status-label">Direction:</span>
                        <span class="status-value" id="direction-display">-</span>
                    </div>

                    <div class="status-row">
                        <span class="status-label">Status:</span>
                        <span class="status-value" id="path-status-display">-</span>
                    </div>

                    <div class="status-row">
                        <span class="status-label">Step:</span>
                        <span class="status-value" id="current-step-display">0 / 0</span>
                    </div>

                    <div class="path-progress-bar">
                        <div class="path-progress-fill" id="path-progress-fill" style="width: 0%;">0%</div>
                    </div>
                </div>
            </section>

            <section id="page-events" class="card" style="display:none;">
                <h2>📡 Events Log</h2>
                <div class="action-buttons">
                    <button onclick="loadEvents()">🔄 Refresh Events</button>
                    <button class="btn-danger" onclick="clearAllEvents()">🗑️ Clear All Events</button>
                </div>
                
                <div class="events-wrapper">
                    <table id="event-table">
                        <thead>
                            <tr>
                                <th>Date</th>
                                <th>Time</th>
                                <th>Priority</th>
                                <th>Event</th>
                                <th>Description</th>
                                <th>Action</th>
                            </tr>
                        </thead>
                        <tbody></tbody>
                    </table>
                </div>
            </section>
        </main>
    </div>

    <div class="floating-settings">
        <button id="settings-btn" class="circle-btn">⚙️</button>
        <div class="extra-btns">
            <button id="fullscreen-btn" class="circle-btn">⛶</button>
            <button id="theme-btn" class="circle-btn">🌙</button>
        </div>
    </div>

    <button id="global-stop-btn" class="global-stop-btn">STOP</button>

    <script>
        const distanceSteps = [0, 5, 10, 25, 50, 100];
        let pathSteps = [];
        let pathStatusInterval = null;

        const pages = ['status', 'manual', 'path', 'events'];
        function show(p) {
            pages.forEach(x => {
                document.getElementById('page-' + x).style.display = (x === p ? 'block' : 'none');
                document.getElementById('nav-' + x).classList.toggle('active', x === p);
            });
            if (p === 'events') loadEvents();
            if (p === 'status') refreshStatus();
            if (p === 'path') {
                startPathStatusPolling();
            } else {
                stopPathStatusPolling();
            }
        }

        function toggleNav() {
            const sidebar = document.getElementById('sidebar');
            const toggleBtn = sidebar.querySelector('.toggle-btn');
            const collapsed = sidebar.classList.toggle('collapsed');
            toggleBtn.textContent = collapsed ? "»" : "«";
        }

        async function refreshStatus() {
            try {
                const res = await fetch('/status');
                const data = await res.json();

                const connBadge = document.getElementById('status-connection');
                const actionBadge = document.getElementById('rover-action');

                if (data.connection === 'Online') {
                    connBadge.textContent = 'Online';
                    connBadge.className = 'badge online';
                } else {
                    connBadge.textContent = 'Offline';
                    connBadge.className = 'badge offline';
                }

                actionBadge.textContent = data.action;
                if (data.action === 'Object Detected') {
                    actionBadge.className = 'badge object-detected';
                } else if (data.action === 'Idle') {
                    actionBadge.className = 'badge idle';
                } else if (data.action === 'Working') {
                    actionBadge.className = 'badge working';
                } else {
                    actionBadge.className = 'badge offline';
                }
            } catch (e) {
                const connBadge = document.getElementById('status-connection');
                const actionBadge = document.getElementById('rover-action');
                connBadge.textContent = 'Offline';
                connBadge.className = 'badge offline';
                actionBadge.textContent = 'Unknown';
                actionBadge.className = 'badge offline';
            }
        }

        function updateDistanceDisplay(index) {
            const value = distanceSteps[parseInt(index, 10)];
            document.getElementById("distance-value").textContent = value + " cm";
        }

        document.getElementById('distance-slider').addEventListener('input', function() {
            updateDistanceDisplay(this.value);
        });

        document.getElementById('angle-slider').addEventListener('input', function() {
            document.getElementById('angle-value').textContent = this.value + '°';
        });

        document.querySelectorAll('.dpad-btn').forEach(btn => {
            btn.addEventListener('click', async () => {
                const action = btn.dataset.action;
                if (!action) return;

                let value = 0;
                if (action === 'Forward' || action === 'Backward') {
                    const idx = parseInt(document.getElementById('distance-slider').value, 10);
                    value = distanceSteps[idx];
                } else if (action === 'Left' || action === 'Right') {
                    value = parseInt(document.getElementById('angle-slider').value, 10);
                }

                const prefix = action[0];
                const command = `${prefix}-${value}`;
                
                try {
                    const res = await fetch('/manual_cmd', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ command })
                    });
                    const data = await res.json();
                    showNotification(`Command sent: ${command}`);
                    refreshStatus();
                } catch (e) {
                    showNotification('Error sending command');
                }
            });
        });

        function addPathStep() {
            const type = document.getElementById('movement-type').value;
            const value = parseInt(document.getElementById('movement-value').value);
            
            if (!value || value <= 0) {
                showNotification('Please enter a valid value');
                return;
            }

            pathSteps.push({ type, value });
            renderPathList();
            document.getElementById('movement-value').value = '';
            showNotification('Step added');
        }

        function renderPathList() {
            const list = document.getElementById('path-list');
            
            if (pathSteps.length === 0) {
                list.innerHTML = '<p style="color: var(--muted); text-align: center;">No steps added yet</p>';
                return;
            }

            list.innerHTML = pathSteps.map((step, idx) => `
                <div class="path-item">
                    <span class="path-item-text">${idx + 1}. ${step.type.replace('_', ' ').toUpperCase()} - ${step.value}${step.type.includes('rotate') ? '°' : 'cm'}</span>
                    <button class="delete-btn" onclick="deletePathStep(${idx})">Delete</button>
                </div>
            `).join('');
        }

        function deletePathStep(idx) {
            pathSteps.splice(idx, 1);
            renderPathList();
            showNotification('Step deleted');
        }

        function clearAllSteps() {
            if (confirm('Clear all path steps?')) {
                pathSteps = [];
                renderPathList();
                showNotification('All steps cleared');
            }
        }

        async function uploadPath() {
            if (pathSteps.length === 0) {
                showNotification('No steps to upload');
                return;
            }

            try {
                const autoLoop = document.getElementById('auto-loop-toggle')?.checked || false;

                const res = await fetch('/upload_path', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ steps: pathSteps, auto_loop: autoLoop })
                });

                const data = await res.json();
                showNotification(data.message);

                if (data.status === 'ok') {
                    pathSteps = [];
                    renderPathList();
                    document.getElementById('path-status-panel').style.display = 'block';
                    startPathStatusPolling();
                }
            } catch (e) {
                showNotification('Upload failed');
            }
        }

        async function updatePathStatus() {
            try {
                const res = await fetch('/path_status');
                const data = await res.json();
                
                if (!data.active) {
                    document.getElementById('path-status-panel').style.display = 'none';
                    stopPathStatusPolling();
                    return;
                }

                document.getElementById('path-status-panel').style.display = 'block';
                document.getElementById('current-step-display').textContent = `${data.current_step} / ${data.total_steps}`;
                document.getElementById('direction-display').textContent = data.is_returning ? 'Returning' : 'Forward';
                
                let statusText = 'Moving';
                if (data.obstacle_detected) {
                    statusText = 'Obstacle Detected';
                } else if (data.is_returning) {
                    statusText = 'Returning to Start';
                }
                document.getElementById('path-status-display').textContent = statusText;
                
                const progress = (data.current_step / data.total_steps) * 100;
                document.getElementById('path-progress-fill').style.width = progress + '%';
                document.getElementById('path-progress-fill').textContent = Math.round(progress) + '%';
                
            } catch (e) {
                console.error('Failed to update path status');
            }
        }

        function startPathStatusPolling() {
            if (pathStatusInterval) {
                clearInterval(pathStatusInterval);
            }
            updatePathStatus();
            pathStatusInterval = setInterval(updatePathStatus, 1000);
        }

        function stopPathStatusPolling() {
            if (pathStatusInterval) {
                clearInterval(pathStatusInterval);
                pathStatusInterval = null;
            }
        }

        async function loadEvents() {
            try {
                const res = await fetch('/events');
                const data = await res.json();
                renderEvents(data.events || []);
            } catch (e) {
                showNotification('Failed to load events');
            }
        }

        function renderEvents(events) {
            const tbody = document.querySelector('#event-table tbody');
            
            if (!events || events.length === 0) {
                tbody.innerHTML = '<tr><td colspan="6" style="text-align:center;color:var(--muted)">No events logged</td></tr>';
                return;
            }

            tbody.innerHTML = events.map((ev, idx) => `
                <tr>
                    <td>${ev.date}</td>
                    <td>${ev.time}</td>
                    <td class="importance-${(ev.importance || '').toLowerCase()}">${ev.importance}</td>
                    <td>${ev.name}</td>
                    <td>${ev.description}</td>
                    <td><button class="delete-btn" onclick="deleteEvent(${idx})">Delete</button></td>
                </tr>
            `).join('');
        }

        async function deleteEvent(idx) {
            try {
                const res = await fetch('/delete_event', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ index: idx })
                });
                await res.json();
                loadEvents();
                showNotification('Event deleted');
            } catch (e) {
                showNotification('Failed to delete event');
            }
        }

        async function clearAllEvents() {
            if (confirm('Clear all events?')) {
                try {
                    const res = await fetch('/clear_events', { method: 'POST' });
                    await res.json();
                    loadEvents();
                    showNotification('All events cleared');
                } catch (e) {
                    showNotification('Failed to clear events');
                }
            }
        }

        document.getElementById('global-stop-btn').onclick = async () => {
            try {
                await fetch('/stop', { method: 'POST' });
                showNotification('EMERGENCY STOP ACTIVATED');
                refreshStatus();
                document.getElementById('path-status-panel').style.display = 'none';
                stopPathStatusPolling();
            } catch (e) {
                showNotification('Stop command failed');
            }
        };

        function showNotification(message) {
            const container = document.getElementById('notification-container');
            const note = document.createElement('div');
            note.className = 'notification';
            note.textContent = message;
            container.appendChild(note);
            setTimeout(() => note.remove(), 4000);
        }

        setInterval(() => {
            const now = new Date();
            document.getElementById('clock').textContent = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
            document.getElementById('date').textContent = now.toLocaleDateString([], { weekday: 'short', day: 'numeric', month: 'short' });
        }, 1000);

        const settingsBtn = document.getElementById('settings-btn');
        const floatingSettings = document.querySelector('.floating-settings');
        settingsBtn.onclick = () => floatingSettings.classList.toggle('active');

        document.getElementById('fullscreen-btn').onclick = () => {
            if (!document.fullscreenElement) document.documentElement.requestFullscreen();
            else document.exitFullscreen();
        };

        document.getElementById('theme-btn').onclick = () => {
            const t = document.body.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
            document.body.setAttribute('data-theme', t);
            document.getElementById('theme-btn').textContent = t === 'dark' ? '🌙' : '☀️';
        };

        updateDistanceDisplay(0);
        refreshStatus();
        loadEvents();
    </script>
</body>
</html>
"""

def tcp_server():
    global Client_Socket
    
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((TCP_HOST, TCP_PORT))
    server.listen(1)
    
    print(f"TCP Server listening on {TCP_HOST}:{TCP_PORT}")
    add_event("Low", "Server Started", f"TCP server started on port {TCP_PORT}")
    
    while True:
        print("Waiting for rover connection...")
        Client_Socket, addr = server.accept()
        print(f"Connected to {addr}")
        add_event("Medium", "Rover Connected", f"Connection established from {addr[0]}")
        
        handle_client(Client_Socket)
        
        print("Client disconnected")
        add_event("Medium", "Rover Disconnected", "Connection lost with rover")
        Client_Socket = None
        update_rover_status("Offline")

def handle_client(sock):
    global Client_Socket, Rover_Status, Path_Active, Current_Step_Index, Stop_Requested
    global Is_Returning, Obstacle_Detected, Turn_In_Progress, Waiting_For_Turn, Partial_Step_Progress
    
    update_rover_status("Idle")
    
    try:
        while True:
            data = sock.recv(1024)
            if not data:
                break
                
            message = data.decode().strip()
            print(f"Received: {message}")
            
            if message.startswith("OBJ_WAIT:"):
                # Obstacle detected with progress: OBJ_WAIT:45.2
                progress_str = message.split(":")[1]
                Partial_Step_Progress = float(progress_str) / 100.0
                handle_object_waiting()
                
            elif message.startswith("OBJ_BLOCKED:"):
                # Object still there, with progress: OBJ_BLOCKED:45.2
                progress_str = message.split(":")[1]
                Partial_Step_Progress = float(progress_str) / 100.0
                handle_object_blocked()
                
            elif message == "OBJ_CLEAR":
                handle_object_cleared()
                
            elif message == "OBJ":
                handle_object_detected_manual()
                
            elif message == "OK":
                if Waiting_For_Turn:
                    Waiting_For_Turn = False
                    Turn_In_Progress = False
                    start_return_path_from_obstacle()
                elif Turn_In_Progress:
                    Turn_In_Progress = False
                else:
                    handle_step_complete()
                    
            elif message == "READY":
                update_rover_status("Idle")
                
    except Exception as e:
        print(f"Client error: {e}")
        add_event("High", "Connection Error", f"Error in rover communication: {str(e)}")
    finally:
        sock.close()
        Client_Socket = None
        update_rover_status("Offline")

def update_rover_status(status):
    global Rover_Status
    Rover_Status = status

def send_to_rover(message):
    global Client_Socket
    
    if Client_Socket is None:
        print("Not connected to rover")
        return False
    
    try:
        Client_Socket.send((message + "\n").encode())
        print(f"Sent to rover: {message}")
        return True
    except Exception as e:
        print(f"Send error: {e}")
        add_event("High", "Send Error", f"Failed to send command: {str(e)}")
        Client_Socket = None
        update_rover_status("Offline")
        return False

def handle_object_waiting():
    global Obstacle_Detected
    Obstacle_Detected = True
    update_rover_status("Object Detected")
    add_event("High", "Object Detected", f"Rover waiting for obstacle to clear (progress: {Partial_Step_Progress*100:.1f}%)")

def handle_object_cleared():
    global Obstacle_Detected
    Obstacle_Detected = False
    update_rover_status("Working")
    add_event("Medium", "Obstacle Cleared", "Obstacle cleared, resuming movement")

def handle_object_blocked():
    global Obstacle_Detected, Waiting_For_Turn, Turn_In_Progress
    Obstacle_Detected = True
    Waiting_For_Turn = True
    Turn_In_Progress = True
    update_rover_status("Object Detected")
    add_event("High", "Path Blocked", f"Obstacle blocked path at {Partial_Step_Progress*100:.1f}%, turning 180° to return")
    
    send_to_rover("T")

def handle_object_detected_manual():
    update_rover_status("Object Detected")
    add_event("Medium", "Object Detected", "Obstacle detected during manual control")

def handle_step_complete():
    global Current_Step_Index, Current_Path, Path_Active, Stop_Requested
    global Is_Returning, Obstacle_Detected, Turn_In_Progress, Auto_Loop, Original_Path, Partial_Step_Progress
    
    if not Path_Active or Stop_Requested:
        update_rover_status("Idle")
        Path_Active = False
        Is_Returning = False
        Obstacle_Detected = False
        Partial_Step_Progress = 0.0
        return
    
    Partial_Step_Progress = 0.0
    Current_Step_Index += 1
    
    if Is_Returning:
        if Current_Step_Index < len(Current_Path):
            send_next_step()
        else:
            Turn_In_Progress = True
            send_to_rover("T")
            time.sleep(2)
            
            if Auto_Loop:
                Current_Path = [step.copy() for step in Original_Path]
                Current_Step_Index = 0
                Path_Active = True
                Is_Returning = False
                Obstacle_Detected = False
                update_rover_status("Working")
                add_event("Medium", "Loop Restart", "Starting next loop iteration")
                send_next_step()
            else:
                Path_Active = False
                Is_Returning = False
                Obstacle_Detected = False
                update_rover_status("Idle")
                add_event("Medium", "Path Complete", "Rover returned to start position")
    else:
        if Current_Step_Index < len(Current_Path):
            send_next_step()
        else:
            Turn_In_Progress = True
            send_to_rover("T")
            time.sleep(2)
            start_return_path()

def send_next_step():
    global Current_Path, Current_Step_Index, Stop_Requested
    
    if Stop_Requested:
        update_rover_status("Idle")
        return
    
    if Current_Step_Index < len(Current_Path):
        step = Current_Path[Current_Step_Index]
        cmd = format_step_command(step)
        send_to_rover(cmd)
        update_rover_status("Working")

def start_return_path():
    global Current_Path, Current_Step_Index, Is_Returning, Original_Path
    
    Is_Returning = True
    reversed_steps = []
    
    for step in reversed(Original_Path):
        rev_step = step.copy()
        if step['type'] == 'rotate_cw':
            rev_step['type'] = 'rotate_ccw'
        elif step['type'] == 'rotate_ccw':
            rev_step['type'] = 'rotate_cw'
        reversed_steps.append(rev_step)
    
    Current_Path = reversed_steps
    Current_Step_Index = 0
    
    if len(Current_Path) > 0:
        send_next_step()
        add_event("Medium", "Return Path Started", "Starting return journey to start point")

def start_return_path_from_obstacle():
    global Current_Path, Current_Step_Index, Is_Returning, Original_Path, Partial_Step_Progress

    reversed_steps = []
    steps_completed_before_obstacle = Current_Step_Index
    
    if Partial_Step_Progress > 0.0:
        partial_step = Current_Path[Current_Step_Index].copy()
        partial_value = partial_step['value'] * Partial_Step_Progress
        partial_step['value'] = partial_value
        reversed_steps.append(partial_step)
    
    for i in range(steps_completed_before_obstacle - 1, -1, -1):
        step = Original_Path[i].copy()
        if not Is_Returning:
            if step['type'] == 'rotate_cw':
                step['type'] = 'rotate_ccw'
            elif step['type'] == 'rotate_ccw':
                step['type'] = 'rotate_cw'
            reversed_steps.append(step)
        else:
            reversed_steps.append(step)
    
    Current_Path = reversed_steps
    Current_Step_Index = 0
    Partial_Step_Progress = 0.0

    Is_Returning = not Is_Returning
    
    if len(Current_Path) > 0:
        send_next_step()
        add_event("High", "Emergency Return", f"Returning to start from step {steps_completed_before_obstacle + 1}")

def format_step_command(step):
    mapping = {
        'forward': 'F',
        'backward': 'B',
        'rotate_cw': 'R',
        'rotate_ccw': 'L'
    }
    code = mapping.get(step['type'], 'F')
    return f"{code}-{step['value']}"

@app.route('/')
def index():
    return render_template_string(INDEX_HTML)

@app.route('/status')
def status():
    global Rover_Status, Client_Socket
    
    connection = "Online" if Client_Socket else "Offline"
    action = Rover_Status
    
    if Client_Socket and Rover_Status == "Idle":
        send_to_rover("S")
    
    return jsonify({
        "connection": connection,
        "action": action
    })

@app.route('/path_status')
def path_status():
    global Path_Active, Current_Step_Index, Current_Path, Is_Returning, Obstacle_Detected
    
    return jsonify({
        "active": Path_Active,
        "current_step": Current_Step_Index + 1 if Path_Active else 0,
        "total_steps": len(Current_Path) if Path_Active else 0,
        "is_returning": Is_Returning,
        "obstacle_detected": Obstacle_Detected
    })

@app.route('/manual_cmd', methods=['POST'])
def manual_cmd():
    global Stop_Requested
    
    Stop_Requested = False
    
    data = request.json
    command = data.get('command')
    
    if not send_to_rover(command):
        return jsonify({"status": "error", "message": "Failed to send"})
    
    update_rover_status("Working")
    
    return jsonify({"status": "ok"})

@app.route('/upload_path', methods=['POST'])
def upload_path():
    global Current_Path, Original_Path, Current_Step_Index, Path_Active, Stop_Requested
    global Is_Returning, Obstacle_Detected, Auto_Loop, Partial_Step_Progress
    
    Stop_Requested = False
    Is_Returning = False
    Obstacle_Detected = False
    Partial_Step_Progress = 0.0
    
    data = request.json
    steps = data.get('steps', [])
    Auto_Loop = data.get('auto_loop', False)
    
    if len(steps) == 0:
        return jsonify({"status": "error", "message": "No steps provided"})
    
    Original_Path = [step.copy() for step in steps]
    Current_Path = [step.copy() for step in steps]
    Current_Step_Index = 0
    Path_Active = True
    
    if not send_to_rover("P"):
        return jsonify({"status": "error", "message": "Failed to enable path mode"})
    
    time.sleep(0.5)
    send_next_step()
    add_event("Medium", "Path Uploaded", f"Path with {len(steps)} steps uploaded and started")
    
    return jsonify({"status": "ok", "message": f"Path started with {len(steps)} steps"})

@app.route('/stop', methods=['POST'])
def stop():
    global Stop_Requested, Path_Active, Is_Returning, Obstacle_Detected, Waiting_For_Turn, Partial_Step_Progress
    
    Stop_Requested = True
    Path_Active = False
    Is_Returning = False
    Obstacle_Detected = False
    Waiting_For_Turn = False
    Partial_Step_Progress = 0.0
    
    send_to_rover("X")
    update_rover_status("Idle")
    add_event("High", "Emergency Stop", "Emergency stop activated by user")
    
    return jsonify({"status": "ok"})

@app.route('/events')
def get_events():
    return jsonify({"events": Events_Log})

@app.route('/delete_event', methods=['POST'])
def delete_event():
    data = request.json
    idx = data.get('index')
    
    if 0 <= idx < len(Events_Log):
        Events_Log.pop(idx)
        save_events()
        return jsonify({"status": "ok"})
    
    return jsonify({"status": "error"})

@app.route('/clear_events', methods=['POST'])
def clear_events():
    global Events_Log
    Events_Log = []
    save_events()
    add_event("Low", "Events Cleared", "All events cleared by user")
    return jsonify({"status": "ok"})

if __name__ == "__main__":
    load_events()
    threading.Thread(target=tcp_server, daemon=True).start()
    app.run(host=FLASK_HOST, port=FLASK_PORT, debug=False)