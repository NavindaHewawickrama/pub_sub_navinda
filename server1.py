import socket
import sys
import threading

def handle_client(client_socket, address):
    """Handle individual client connections"""
    print(f"🔗 New connection from {address}")
    
    try:
        while True:
            # Receive data from client
            message = client_socket.recv(1024).decode('utf-8')
            
            if not message:
                break
                
            print(f"📨 From {address}: {message}")
            
            # Check for termination
            if message.strip().lower() == "terminate":
                print(f"❌ Client {address} requested termination")
                break
                
    except Exception as e:
        print(f"⚠️ Error with client {address}: {e}")
    finally:
        client_socket.close()
        print(f"🔌 Connection closed with {address}")

def start_server(port):
    """Start the server and listen for connections"""
    # Create socket
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    
    # Allow reuse of address
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    try:
        # Bind to all interfaces on the specified port
        server_socket.bind(('0.0.0.0', port))
        server_socket.listen(5)  # Queue up to 5 connections
        
        print(f"🚀 Server started on port {port}")
        print("📡 Waiting for connections...")
        print("💡 Type 'terminate' on client to disconnect")
        
        while True:
            # Accept client connection
            client_socket, address = server_socket.accept()
            
            # Handle client in a new thread
            client_thread = threading.Thread(
                target=handle_client, 
                args=(client_socket, address)
            )
            client_thread.daemon = True
            client_thread.start()
            
    except KeyboardInterrupt:
        print("\n🛑 Server shutdown requested")
    except Exception as e:
        print(f"❌ Server error: {e}")
    finally:
        server_socket.close()
        print("👋 Server closed")

if __name__ == "__main__":
    # Check command line arguments
    if len(sys.argv) != 2:
        print("Usage: python server.py <PORT>")
        sys.exit(1)
    
    try:
        port = int(sys.argv[1])
        if not (1 <= port <= 65535):
            raise ValueError("Port must be between 1 and 65535")
        
        start_server(port)
        
    except ValueError as e:
        print(f"Invalid port: {e}")
        sys.exit(1)
        
        
###instructions after writing the code
#open new terminal in the project folder
# type -> python server.py 5000
#open another terminal 
# type -> python client.py 127.0.0.1 5000

## no you should see 2 terminals side by side
##if you want open another terminal and type python client.py 127.0.0.1 5000