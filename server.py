import socket
import sys
import threading

class PubSubServer:
    def __init__(self):
        self.clients = {}  
        self.lock = threading.Lock()  # Thread safety for shared data

    def handle_client(self, client_socket, address):
        client_type = None
        
        try:
            # First message from client should be their type
            initial_message = client_socket.recv(1024).decode('utf-8')
            
            if not initial_message:
                return
                
            # Parse client type (format: "TYPE:PUBLISHER" or "TYPE:SUBSCRIBER")
            if initial_message.startswith("TYPE:"):
                client_type = initial_message.split(":")[1].upper()
                
                with self.lock:
                    self.clients[client_socket] = {
                        "type": client_type,
                        "address": address
                    }
                
                print(f"🔗 New {client_type} connected from {address}")
                client_socket.sendall(f"✅ Connected as {client_type}".encode('utf-8'))
            else:
                print(f"Invalid client handshake from {address}")
                return

            # Handle messages based on client type
            while True:
                message = client_socket.recv(1024).decode('utf-8')
                
                if not message:
                    break
                    
                print(f"From {client_type} {address}: {message}")
                
                # Check for termination
                if message.strip().lower() == "terminate":
                    print(f"{client_type} {address} requested termination")
                    break
                
                # If publisher sends message, broadcast to all subscribers
                if client_type == "PUBLISHER" and message.lower() != "terminate":
                    self.broadcast_to_subscribers(message, f"{address}: {message}")
                    
        except Exception as e:
            print(f"Error with {client_type} {address}: {e}")
        finally:
            with self.lock:
                if client_socket in self.clients:
                    del self.clients[client_socket]
            client_socket.close()
            print(f"{client_type} disconnected from {address}")

    def broadcast_to_subscribers(self, message, formatted_message):
        with self.lock:
            disconnected_clients = []
            
            for client_socket, client_info in self.clients.items():
                if client_info["type"] == "SUBSCRIBER":
                    try:
                        client_socket.sendall(formatted_message.encode('utf-8'))
                    except:
                        # Mark for removal if sending fails
                        disconnected_clients.append(client_socket)
            
            # Remove disconnected clients
            for client_socket in disconnected_clients:
                del self.clients[client_socket]
                print(f"Cleaned up disconnected subscriber")

    def start_server(self, port):
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
        try:
            server_socket.bind(('0.0.0.0', port))
            server_socket.listen(5)
            
            print(f"Pub/Sub Server started on port {port}")
            print("Waiting for Publishers and Subscribers...")
            print("Publishers send messages, Subscribers receive them")
            print("Type 'terminate' on any client to disconnect")
            
            while True:
                client_socket, address = server_socket.accept()
                
                # Handle each client in a new thread
                client_thread = threading.Thread(
                    target=self.handle_client,
                    args=(client_socket, address)
                )
                client_thread.daemon = True
                client_thread.start()
                
        except KeyboardInterrupt:
            print("\nServer shutdown requested")
        except Exception as e:
            print(f"Server error: {e}")
        finally:
            server_socket.close()
            print("Server closed")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python server.py <PORT>")
        sys.exit(1)
    
    try:
        port = int(sys.argv[1])
        server = PubSubServer()
        server.start_server(port)
    except ValueError:
        print("Invalid port number")
        sys.exit(1)