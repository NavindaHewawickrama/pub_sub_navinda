import socket
import sys
import threading

class PubSubClient:
    def __init__(self, server_ip, server_port, client_type):
        self.server_ip = server_ip
        self.server_port = server_port
        self.client_type = client_type.upper()
        self.client_socket = None

    def receive_messages(self):
        try:
            while True:
                message = self.client_socket.recv(1024).decode('utf-8')
                if not message:
                    break
                print(f"\n{message}\n> ", end='')  # Print received message
        except:
            pass  # Connection closed

    def start_client(self):
        self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        
        try:
            # Connect to server
            self.client_socket.connect((self.server_ip, self.server_port))
            
            # Send client type to server first
            self.client_socket.sendall(f"TYPE:{self.client_type}".encode('utf-8'))
            
            # Wait for server confirmation
            confirmation = self.client_socket.recv(1024).decode('utf-8')
            print(confirmation)
            
            if self.client_type == "SUBSCRIBER":
                print("Listening for messages from publishers...")
                print("You will receive messages from all publishers")
                
                # Start thread to receive messages
                receiver_thread = threading.Thread(target=self.receive_messages)
                receiver_thread.daemon = True
                receiver_thread.start()
            
            elif self.client_type == "PUBLISHER":
                print("You are a publisher. Type messages to send to all subscribers:")
            
            print("Type 'terminate' to disconnect\n")
            
            # Main input loop
            while True:
                if self.client_type == "PUBLISHER":
                    message = input("> ")
                    self.client_socket.sendall(message.encode('utf-8'))
                    
                    if message.strip().lower() == "terminate":
                        break
                else:
                    # Subscribers don't send messages, just wait
                    message = input()  # Just wait for enter key
                    if message.strip().lower() == "terminate":
                        self.client_socket.sendall("terminate".encode('utf-8'))
                        break
                        
        except ConnectionRefusedError:
            print(f"Could not connect to {self.server_ip}:{self.server_port}")
            print("Make sure the server is running!")
        except Exception as e:
            print(f"Client error: {e}")
        finally:
            self.client_socket.close()
            print("🔌 Disconnected from server")

if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("Usage: python client.py <SERVER_IP> <SERVER_PORT> <PUBLISHER|SUBSCRIBER>")
        sys.exit(1)
    
    try:
        server_ip = sys.argv[1]
        server_port = int(sys.argv[2])
        client_type = sys.argv[3].upper()
        
        if client_type not in ["PUBLISHER", "SUBSCRIBER"]:
            raise ValueError("Client type must be PUBLISHER or SUBSCRIBER")
        
        if not (1 <= server_port <= 65535):
            raise ValueError("Port must be between 1 and 65535")
        
        client = PubSubClient(server_ip, server_port, client_type)
        client.start_client()
        
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)