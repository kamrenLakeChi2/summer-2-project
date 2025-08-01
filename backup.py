import socket
import os
import urllib.parse
import hashlib
import sqlite3
import secrets
import time

# Database connections
login_conn = sqlite3.connect('login.db')
sessions_conn = sqlite3.connect('sessions.db')
login_conn.row_factory = sqlite3.Row

# ----------------------
# Session handling
# ----------------------
def create_session(username):
    """Create a new session and store it in the database."""
    session_id = secrets.token_hex(16)
    expires_at = int(time.time()) + 3600  # 1 hour expiry
    cursor = sessions_conn.cursor()
    cursor.execute(
        "INSERT INTO sessions (session_id, username, expires_at) VALUES (?, ?, ?)",
        (session_id, username, expires_at)
    )
    sessions_conn.commit()
    return session_id

def get_session(request):
    """Extract session_id from Cookie header and look up username."""
    headers = request.split('\r\n')
    cookies = [h for h in headers if h.lower().startswith('cookie:')]
    if not cookies:
        return None

    cookie_str = cookies[0].split(":", 1)[1].strip()
    cookie_parts = cookie_str.split(";")
    session_id = None

    for part in cookie_parts:
        if part.strip().startswith("session_id="):
            session_id = part.strip().split("=", 1)[1]
            break

    if not session_id:
        return None

    cursor = sessions_conn.cursor()
    cursor.execute(
        "SELECT username, expires_at FROM sessions WHERE session_id=?",
        (session_id,)
    )
    result = cursor.fetchone()

    if result and result[1] > int(time.time()):
        return result[0]  # username
    return None

# ----------------------
# Template rendering
# ----------------------
def render_template(filename, context):
    """Replace {{key}} in file with context[key]."""
    content = get_file(filename)
    if isinstance(content, bytes):
        content = content.decode()

    for key, value in context.items():
        content = content.replace(f"{{{{{key}}}}}", str(value))

    return content

# ----------------------
# Routing system
# ----------------------
ROUTES = {}

def route(path):
    """Register a function as a route handler."""
    def decorator(func):
        ROUTES[path] = func
        return func
    return decorator

# ----------------------
# File handling
# ----------------------
def get_file(filename, content_type="text/html"):
    """Retrieve a file from the server and return it as an HTTP response."""
    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        file_path = os.path.join(base_dir, filename)

        if content_type.startswith(("image/", "video/")):
            with open(file_path, "rb") as f:
                content = f.read()
            header = f"HTTP/1.1 200 OK\nContent-Type: {content_type}\n\n"
            return header.encode("utf-8") + content

        else:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
            return f"HTTP/1.1 200 OK\nContent-Type: {content_type}\n\n{content}"

    except Exception:
        if content_type.startswith("image/"):
            return b"HTTP/1.1 500 INTERNAL SERVER ERROR\n\nError loading file: " + filename.encode("utf-8")
        else:
            return f"HTTP/1.1 500 INTERNAL SERVER ERROR\n\nError loading file: {filename}"

def static_file_route(request, filename=None):
    if request == '':
        return None
    path = request.split(" ")[1]
    filename = path.lstrip("/")
    if not filename:
        return None

    ext = os.path.splitext(filename)[1].lower()
    content_type = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".gif": "image/gif",
        ".bmp": "image/bmp",
        ".webp": "image/webp",
        ".avif": "image/avif",
        ".svg": "image/svg+xml",
        ".ico": "image/x-icon",
        ".css": "text/css",
        ".js": "application/javascript",
        ".json": "application/json",
        ".xml": "application/xml",
        ".pdf": "application/pdf",
        ".txt": "text/plain",
        ".mp4": "video/mp4",
        ".webm": "video/webm",
        ".ogg": "video/ogg"
    }
    if ext in content_type:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        file_path = os.path.join(base_dir, filename)
        if os.path.isfile(file_path):
            return get_file(filename, content_type[ext])
    return None

# ----------------------
# Request handling
# ----------------------
def handle_request(request):
    try:
        path = request.split(" ")[1]
    except IndexError:
        path = "/"

    handler = ROUTES.get(path)
    if handler:
        if "/api" in path:
            return handler(request)
        else:
            return handler()

    if request is not None:
        static_response = static_file_route(request)
        if static_response is not None:
            return static_response

    return "HTTP/1.1 404 NOT FOUND\n\nPage not found."

# ----------------------
# Password hashing
# ----------------------
def hash_password(password):
    salt = os.urandom(16)
    hashed = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 100_000)
    return salt.hex(), hashed.hex()

def hash_password_with_salt(password, salt):
    hashed = hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), 100_000)
    return hashed.hex()

# ----------------------
# Form parsing
# ----------------------
def parse_form_data(request):
    try:
        body = request.split('\r\n\r\n', 1)[1]
    except (IndexError, AttributeError):
        return {}
    return dict(urllib.parse.parse_qsl(body))

# ----------------------
# Server startup
# ----------------------
def start_server():
    server_socket = socket.socket()
    server_socket.bind(('localhost', 8000))
    server_socket.listen(1)
    print("Listening on http://localhost:8000")

    while True:
        client_connection, client_address = server_socket.accept()
        request = client_connection.recv(1024).decode()
        print(f"Received request:\n{request}")
        response = handle_request(request)

        if isinstance(response, bytes):
            try:
                client_connection.sendall(response)
            except Exception as e:
                print("Error with client connection:", e)
        else:
            try:
                client_connection.sendall(response.encode())
            except Exception as e:
                print("Client disconnected before response could be sent.")

        client_connection.close()

# ----------------------
# Routes
# ----------------------
@route("/")
def index(request=None):
    username = get_session(request) if request else None
    cursor = login_conn.cursor()
    cursor.execute("SELECT first_name, last_name FROM users WHERE username=?", (username,))
    row = cursor.fetchone()
    if row:
        context = dict(row)
    else:
        context = {"first_name": "Guest", "last_name": "User"}
    return render_template("home.html", context)


# ======= PUBLIC PAGE ROUTES =======

@route("/about")
def about(request=None):
    return get_file("about.html")  # Change to render_template if you need {{placeholders}}

@route("/shop")
def shop(request=None):
    return get_file("shop.html")

@route("/contact")
def contact(request=None):
    return get_file("contact.html")

@route("/signup")
def signup(request=None):
    return get_file("signup.html")

@route("/home")
def shop(request=None):
    return get_file("home.html")

@route("/trending")
def shop(request=None):
    return get_file("trending.html")

@route("/signin")
def signup(request=None):
    return get_file("signin.html")

@route("/product")
def product():
    return get_file("product1.html")

@route("/sholderebrace")
def signup(request=None):
    return get_file("product2.html")

@route("/kneebrace")
def signup(request=None):
    return get_file("product3.html")




@route("/api/login")
def login(request):
    params = parse_form_data(request)
    username = params.get('username')
    password = params.get('password')

    if not username or not password:
        return "HTTP/1.1 400 BAD REQUEST\n\nMissing username or password."

    cursor = login_conn.cursor()
    cursor.execute("SELECT salt, password_hash FROM users WHERE username=?", (username,))
    result = cursor.fetchone()

    if not result:
        return "HTTP/1.1 401 UNAUTHORIZED\n\nLogin failed: Invalid username or password."

    salt, stored_hash = result
    password_hash = hash_password_with_salt(password, salt)

    if password_hash != stored_hash:
        return "HTTP/1.1 401 UNAUTHORIZED\n\nLogin failed: Invalid username or password."

    # Login success — create a session
    session_id = create_session(username)
    return (
        "HTTP/1.1 302 Found\n"
        f"Set-Cookie: session_id={session_id}; Path=/; HttpOnly; SameSite=Lax\n"
        "Location: /home\n"  # Redirect browser to /home
        "\n"
    )



@route("/api/create_account")
def create_account(request):
    params = parse_form_data(request)
    username = params.get('username')
    password = params.get('password')
    first_name = params.get('first_name')
    last_name = params.get('last_name')
    email = params.get('email')

    if not username or not password or not first_name or not last_name or not email:
        return "HTTP/1.1 400 BAD REQUEST\n\nMissing required fields."

    cursor = login_conn.cursor()
    salt, password_hash = hash_password(password)
    try:
        cursor.execute(
            "INSERT INTO users (username, salt, password_hash, first_name, last_name, email) VALUES (?, ?, ?, ?, ?, ?)",
            (username, salt, password_hash, first_name, last_name, email)
        )
        login_conn.commit()
        return "HTTP/1.1 201 CREATED\n\nUser created successfully."
    except sqlite3.IntegrityError:
        return "HTTP/1.1 409 CONFLICT\n\nUsername already exists."

# ----------------------
# Run server
# ----------------------
start_server()
