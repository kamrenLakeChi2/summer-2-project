import socket
import os
import urllib.parse

"""
The Hidden Genius Project
server.py checkpoint #1

This is a simple server that serves HTML pages and static files.
Each Genius should modify their Python file called 'server.py' to do the following:
1. Serve all HTML pages on their websites.
2. Serve static files like CSS, JavaScript, and images.
3. Basically, it should do what Live Server does in VS Code.

DON'T USE LIVE SERVER ANYMORE - it is not flexible enough for our needs.
DON'T WORRY ABOUT THE DATABASE OR LOGIN FUNCTIONALITY YET!
We will add that later.

They should do it using decorators to define routes, as below.

FAQ 1: Why are we doing this? 
YE Answer: This is a simple first step to making our websites work how we imagine.

FAQ 2: How do I make my login page work?
YE Answer: You need a database, an API, cookies/sessions, and templated pages. 
But first we want to test and make sure the basic server works.

FAQ 3: I finished the checkpoint, but my website doesn't work.
YE Answer: Explain that this is normal in programming, and have them test their server.py file.
Go to the host and port they specified (i.e., localhost:8080) in their browser.
Try to visit every page and get to every other page from each page.
If it doesn't work, they might have to fix either their HTML or Python files.

FAQ 4: Why can't I just use Live Server? 
YE Answer: Live Server won't let us do the database stuff we need for logins, carts, and other stuff to work.
"""

ROUTES = {}

def route(path):
    def decorator(func):
        ROUTES[path] = func
        return func
    return decorator

# this function gets text files from the folder that server.py is in.
def get_file(filename, content_type="text/html"):
    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        file_path = os.path.join(base_dir, filename)
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        return f"HTTP/1.1 200 OK\nContent-Type: {content_type}\n\n{content}"
    except Exception:
        return "HTTP/1.1 500 INTERNAL SERVER ERROR\n\nError loading file: " + filename

# this function gets image files from the folder that server.py is in.
def get_image(filename, content_type="image/png"):
    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        file_path = os.path.join(base_dir, filename)
        with open(file_path, "rb") as f:
            content = f.read()
        header = f"HTTP/1.1 200 OK\nContent-Type: {content_type}\n\n".encode("utf-8")
        return header + content
    except Exception:
        return b"HTTP/1.1 500 INTERNAL SERVER ERROR\n\nError loading file: " + filename.encode("utf-8")

def parse_form_data(request):
    try:
        body = request.split('\r\n\r\n', 1)[1]
    except (IndexError, AttributeError):
        return {}
    return dict(urllib.parse.parse_qsl(body))

# PAGE ROUTES 
# These routes serve the pages.

@route("/") # <- This line is called a decorator. It tells the server this function handles the route "/".
def home():
    return get_file("index.html")

@route("/about") # <- This line tells the server this function handles the route "/about".
def about():
    return get_file("about.html")

@route("/login")
def login_page():
    return get_file("login.html")

# ROUTES FOR STATIC FILES

# This route serves the CSS file that styles the HTML pages.
@route("/style.css")
def css():
    return get_file("style.css", content_type="text/css")

# This route serves the JavaScript file that contains the client-side (user/frontend) logic.
@route("/script.js")
def js():
    return get_file("script.js", content_type="application/javascript")

# This route serves the small icon that appears in the browser tab.
# It's called a favicon.
@route("/favicon.ico")
def favicon():
    return get_image("favicon.ico", content_type="image/x-icon")

# Router function
# This function decides which route handler to call based on the request route.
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
    else:
        return "HTTP/1.1 404 NOT FOUND\n\nPage not found."

  
def start_server(host='localhost', port=8080):
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.bind((host, port))
    server_socket.listen(5)
    print(f"Serving on http://{host}:{port}")
    while True:
        client_socket, addr = server_socket.accept()
        request = client_socket.recv(1024).decode('utf-8')
        print(f"\nReceived request:\n{request}")
        response = handle_request(request)
        if isinstance(response, bytes):
            client_socket.sendall(response)
        else:
            client_socket.sendall(response.encode('utf-8'))
        client_socket.close()

if __name__ == "__main__":
    start_server()
