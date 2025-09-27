import time
import jwt
import sqlite3
import requests
from datetime import datetime, date
from flask import Flask, Response, request, jsonify
from flask_cors import CORS
from passlib.context import CryptContext
from contextlib import contextmanager
import json

SECRET_KEY = "CHANGE_ME_SECRET"
JWT_ALGO = "HS256"
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Friend's AI stream (example: MJPEG stream)
AI_STREAM_URL = "http://ai-flask:6000/stream"

app = Flask(__name__)
CORS(app)

# Database setup
def init_db():
    """Initialize the SQLite database and create all necessary tables"""
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    
    # Create users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create weapon_preferences table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS weapon_preferences (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            weapon_type TEXT NOT NULL,
            is_enabled BOOLEAN DEFAULT TRUE,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            UNIQUE(user_id, weapon_type)
        )
    ''')
    
    # Create detection_logs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS detection_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            weapon_type TEXT NOT NULL,
            confidence_score REAL,
            detection_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            date_only DATE DEFAULT (date('now')),
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Create daily_summary table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS daily_summary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            detection_date DATE NOT NULL,
            weapon_type TEXT NOT NULL,
            total_detections INTEGER DEFAULT 0,
            avg_confidence REAL DEFAULT 0.0,
            first_detection TIMESTAMP,
            last_detection TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            UNIQUE(user_id, detection_date, weapon_type)
        )
    ''')
    
    # Create default admin user if it doesn't exist
    cursor.execute('SELECT username FROM users WHERE username = ?', ('admin',))
    if not cursor.fetchone():
        admin_password_hash = pwd_ctx.hash("admin123")
        cursor.execute('INSERT INTO users (username, password_hash) VALUES (?, ?)',
                      ('admin', admin_password_hash))
        admin_user_id = cursor.lastrowid
        
        # Create default weapon preferences for admin
        default_weapons = ['knife', 'pistol', 'heavy_weapon']
        for weapon in default_weapons:
            cursor.execute('''INSERT OR IGNORE INTO weapon_preferences 
                            (user_id, weapon_type, is_enabled) VALUES (?, ?, ?)''',
                          (admin_user_id, weapon, True))
    
    conn.commit()
    conn.close()

@contextmanager
def get_db_connection():
    """Context manager for database connections"""
    conn = sqlite3.connect('users.db')
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def get_user_by_username(username):
    """Get user by username"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        return cursor.fetchone()

def create_user(username, password):
    """Create a new user with default weapon preferences"""
    password_hash = pwd_ctx.hash(password)
    with get_db_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute('INSERT INTO users (username, password_hash) VALUES (?, ?)',
                          (username, password_hash))
            user_id = cursor.lastrowid
            
            # Create default weapon preferences
            default_weapons = ['knife', 'pistol', 'heavy_weapon']
            for weapon in default_weapons:
                cursor.execute('''INSERT INTO weapon_preferences 
                                (user_id, weapon_type, is_enabled) VALUES (?, ?, ?)''',
                              (user_id, weapon, True))
            
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False  # Username already exists

def delete_user(username):
    """Delete a user and all related data"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        user = get_user_by_username(username)
        if user:
            user_id = user['id']
            # Delete all user related data
            cursor.execute('DELETE FROM weapon_preferences WHERE user_id = ?', (user_id,))
            cursor.execute('DELETE FROM detection_logs WHERE user_id = ?', (user_id,))
            cursor.execute('DELETE FROM daily_summary WHERE user_id = ?', (user_id,))
            cursor.execute('DELETE FROM users WHERE username = ?', (username,))
            conn.commit()
            return cursor.rowcount > 0
        return False

def log_detection(user_id, weapon_type, confidence_score=0.85):
    """Log a weapon detection and update daily summary"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        now = datetime.now()
        today = date.today()
        
        # Insert detection log
        cursor.execute('''INSERT INTO detection_logs 
                         (user_id, weapon_type, confidence_score, detection_time, date_only) 
                         VALUES (?, ?, ?, ?, ?)''',
                      (user_id, weapon_type, confidence_score, now, today))
        
        # Update daily summary
        cursor.execute('''INSERT OR REPLACE INTO daily_summary 
                         (user_id, detection_date, weapon_type, total_detections, 
                          avg_confidence, first_detection, last_detection)
                         SELECT ?, ?, ?, 
                                COALESCE((SELECT total_detections FROM daily_summary 
                                         WHERE user_id = ? AND detection_date = ? AND weapon_type = ?), 0) + 1,
                                (SELECT AVG(confidence_score) FROM detection_logs 
                                 WHERE user_id = ? AND date_only = ? AND weapon_type = ?),
                                COALESCE((SELECT first_detection FROM daily_summary 
                                         WHERE user_id = ? AND detection_date = ? AND weapon_type = ?), ?),
                                ?''',
                      (user_id, today, weapon_type, 
                       user_id, today, weapon_type,
                       user_id, today, weapon_type,
                       user_id, today, weapon_type, now,
                       now))
        
        conn.commit()

# ---------- Auth ----------
@app.post("/login")
def login():
    data = request.json
    if not data or not data.get("username") or not data.get("password"):
        return {"error": "Missing credentials"}, 400

    user = get_user_by_username(data["username"])
    if not user or not pwd_ctx.verify(data["password"], user["password_hash"]):
        return {"error": "Invalid credentials"}, 401

    token = jwt.encode({
        "sub": data["username"], 
        "user_id": user["id"],
        "iat": time.time(),
        "exp": time.time() + 3600  # Token expires in 1 hour
    }, SECRET_KEY, algorithm=JWT_ALGO)
    
    return {"access_token": token, "username": data["username"]}

@app.post("/register")
def register():
    data = request.json
    if not data or not data.get("username") or not data.get("password"):
        return {"error": "Missing username or password"}, 400
    
    username = data["username"].strip()
    password = data["password"]
    
    # Validate input
    if len(username) < 3:
        return {"error": "Username must be at least 3 characters long"}, 400
    
    if len(password) < 6:
        return {"error": "Password must be at least 6 characters long"}, 400
    
    # Create user
    if create_user(username, password):
        return {"message": "User created successfully"}, 201
    else:
        return {"error": "Username already exists"}, 409

@app.post("/logout")
def logout():
    return {"message": "Logged out successfully"}

@app.post("/change-password")
def change_password():
    token = request.headers.get('Authorization')
    if not token or not token.startswith('Bearer '):
        return {"error": "Missing or invalid authorization header"}, 401
    
    token = token[7:]  # Remove 'Bearer ' prefix
    user_data = verify_token(token)
    if not user_data:
        return {"error": "Invalid token"}, 401
    
    data = request.json
    if not data or not data.get("current_password") or not data.get("new_password"):
        return {"error": "Missing current_password or new_password"}, 400
    
    current_password = data["current_password"]
    new_password = data["new_password"]
    
    # Validate new password length
    if len(new_password) < 6:
        return {"error": "New password must be at least 6 characters long"}, 400
    
    username = user_data.get('sub')
    user = get_user_by_username(username)
    
    if not user:
        return {"error": "User not found"}, 404
    
    # Verify current password
    if not pwd_ctx.verify(current_password, user["password_hash"]):
        return {"error": "Current password is incorrect"}, 400
    
    # Update password
    new_password_hash = pwd_ctx.hash(new_password)
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('UPDATE users SET password_hash = ? WHERE username = ?',
                      (new_password_hash, username))
        conn.commit()
        
        if cursor.rowcount > 0:
            return {"message": "Password changed successfully"}
        else:
            return {"error": "Failed to update password"}, 500

@app.delete("/delete-account")
def delete_account():
    token = request.headers.get('Authorization')
    if not token or not token.startswith('Bearer '):
        return {"error": "Missing or invalid authorization header"}, 401
    
    token = token[7:]  # Remove 'Bearer ' prefix
    user_data = verify_token(token)
    if not user_data:
        return {"error": "Invalid token"}, 401
    
    username = user_data.get('sub')
    if delete_user(username):
        return {"message": "Account deleted successfully"}
    else:
        return {"error": "Account not found"}, 404

@app.get("/user-info")
def user_info():
    token = request.headers.get('Authorization')
    if not token or not token.startswith('Bearer '):
        return {"error": "Missing or invalid authorization header"}, 401
    
    token = token[7:]  # Remove 'Bearer ' prefix
    user_data = verify_token(token)
    if not user_data:
        return {"error": "Invalid token"}, 401
    
    user = get_user_by_username(user_data.get('sub'))
    if user:
        return {
            "username": user["username"],
            "created_at": user["created_at"]
        }
    else:
        return {"error": "User not found"}, 404

def verify_token(token: str):
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[JWT_ALGO])
    except jwt.ExpiredSignatureError:
        return None
    except Exception:
        return None

# ---------- Weapon Preferences ----------
@app.get("/weapon-preferences")
def get_weapon_preferences():
    token = request.headers.get('Authorization')
    if not token or not token.startswith('Bearer '):
        return {"error": "Missing or invalid authorization header"}, 401
    
    token = token[7:]
    user_data = verify_token(token)
    if not user_data:
        return {"error": "Invalid token"}, 401
    
    user_id = user_data.get('user_id')
    
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''SELECT weapon_type, is_enabled FROM weapon_preferences 
                         WHERE user_id = ? ORDER BY weapon_type''', (user_id,))
        preferences = cursor.fetchall()
        
        # If no preferences exist, create default ones
        if not preferences:
            default_weapons = ['knife', 'pistol', 'heavy_weapon']
            for weapon in default_weapons:
                cursor.execute('''INSERT INTO weapon_preferences 
                                (user_id, weapon_type, is_enabled) VALUES (?, ?, ?)''',
                              (user_id, weapon, True))
            conn.commit()
            
            # Fetch the newly created preferences
            cursor.execute('''SELECT weapon_type, is_enabled FROM weapon_preferences 
                             WHERE user_id = ? ORDER BY weapon_type''', (user_id,))
            preferences = cursor.fetchall()
    
    return {"preferences": [dict(pref) for pref in preferences]}

@app.post("/weapon-preferences")
def update_weapon_preferences():
    token = request.headers.get('Authorization')
    if not token or not token.startswith('Bearer '):
        return {"error": "Missing or invalid authorization header"}, 401
    
    token = token[7:]
    user_data = verify_token(token)
    if not user_data:
        return {"error": "Invalid token"}, 401
    
    data = request.json
    if not data or 'preferences' not in data:
        return {"error": "Missing preferences data"}, 400
    
    user_id = user_data.get('user_id')
    preferences = data['preferences']
    
    with get_db_connection() as conn:
        cursor = conn.cursor()
        for pref in preferences:
            weapon_type = pref.get('weapon_type')
            is_enabled = pref.get('is_enabled', True)
            
            cursor.execute('''UPDATE weapon_preferences 
                             SET is_enabled = ?, updated_at = CURRENT_TIMESTAMP 
                             WHERE user_id = ? AND weapon_type = ?''',
                          (is_enabled, user_id, weapon_type))
        conn.commit()
    
    return {"message": "Preferences updated successfully"}

# ---------- Detection Logging ----------
@app.post("/log-detection")
def log_detection_endpoint():
    """Endpoint to manually log detections (for testing or external systems)"""
    token = request.headers.get('Authorization')
    if not token or not token.startswith('Bearer '):
        return {"error": "Missing or invalid authorization header"}, 401
    
    token = token[7:]
    user_data = verify_token(token)
    if not user_data:
        return {"error": "Invalid token"}, 401
    
    data = request.json
    if not data or not data.get('weapon_type'):
        return {"error": "Missing weapon_type"}, 400
    
    user_id = user_data.get('user_id')
    weapon_type = data['weapon_type']
    confidence_score = data.get('confidence_score', 0.85)
    
    log_detection(user_id, weapon_type, confidence_score)
    
    return {"message": "Detection logged successfully"}

# ---------- Dashboard Data ----------
@app.get("/dashboard-data")
def get_dashboard_data():
    token = request.headers.get('Authorization')
    if not token or not token.startswith('Bearer '):
        return {"error": "Missing or invalid authorization header"}, 401
    
    token = token[7:]
    user_data = verify_token(token)
    if not user_data:
        return {"error": "Invalid token"}, 401
    
    user_id = user_data.get('user_id')
    days = request.args.get('days', 7, type=int)  # Default to last 7 days
    
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # Get daily summary for the last N days
        cursor.execute('''
            SELECT detection_date, weapon_type, total_detections, avg_confidence
            FROM daily_summary 
            WHERE user_id = ? AND detection_date >= date('now', '-{} days')
            ORDER BY detection_date DESC, weapon_type
        '''.format(days), (user_id,))
        daily_data = cursor.fetchall()
        
        # Get total detections by weapon type
        cursor.execute('''
            SELECT weapon_type, SUM(total_detections) as total, AVG(avg_confidence) as avg_conf
            FROM daily_summary 
            WHERE user_id = ? AND detection_date >= date('now', '-{} days')
            GROUP BY weapon_type
            ORDER BY total DESC
        '''.format(days), (user_id,))
        weapon_totals = cursor.fetchall()
        
        # Get recent detections
        cursor.execute('''
            SELECT weapon_type, confidence_score, detection_time
            FROM detection_logs 
            WHERE user_id = ? 
            ORDER BY detection_time DESC 
            LIMIT 20
        ''', (user_id,))
        recent_detections = cursor.fetchall()
    
    return {
        "daily_summary": [dict(row) for row in daily_data],
        "weapon_totals": [dict(row) for row in weapon_totals],
        "recent_detections": [dict(row) for row in recent_detections]
    }

# ---------- Proxy stream with weapon filtering ----------
@app.get("/video")
def video():
    token = request.args.get("token")
    if not token or not verify_token(token):
        return {"error": "Unauthorized"}, 401

    # Simulate weapon detection (in real implementation, this would be integrated with AI model)
    # For demo purposes, we'll randomly log detections
    user_data = verify_token(token)
    if user_data:
        import random
        if random.random() < 0.1:  # 10% chance to log a detection
            weapons = ['pistol', 'rifle', 'knife']
            weapon = random.choice(weapons)
            confidence = random.uniform(0.7, 0.95)
            log_detection(user_data.get('user_id'), weapon, confidence)

    r = requests.get(AI_STREAM_URL, stream=True)
    return Response(r.iter_content(chunk_size=1024),
                    content_type=r.headers.get("Content-Type", "multipart/x-mixed-replace; boundary=frame"))

# Initialize database when the app starts
init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)