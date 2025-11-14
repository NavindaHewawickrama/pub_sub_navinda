import socket
import sys
import threading

class PubSubClient:
    def __init__(self, server_ip, server_port, client_type, topic=None):
        self.server_ip = server_ip
        self.server_port = server_port
        self.client_type = client_type.upper()
        self.topic = topic
        self.client_socket = None

    def receive_messages(self):
        """Thread function to receive messages from server"""
        try:
            while True:
                message = self.client_socket.recv(1024).decode('utf-8')
                if not message:
                    break
                # Print received message without breaking input line
                print(f"\n📩 {message}\n> ", end='', flush=True)
        except:
            pass  # Connection closed

    def start_client(self):
        """Connect to server and handle user input based on client type"""
        self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        
        try:
            # Connect to server
            self.client_socket.connect((self.server_ip, self.server_port))
            
            # Send client type and topic to server
            if self.client_type == "PUBLISHER":
                if not self.topic:
                    print("❌ Publisher must specify a topic")
                    return
                init_message = f"TYPE:PUBLISHER:{self.topic}"
            else:  # SUBSCRIBER
                init_message = "TYPE:SUBSCRIBER"
            
            self.client_socket.sendall(init_message.encode('utf-8'))
            
            # Wait for server confirmation
            confirmation = self.client_socket.recv(1024).decode('utf-8')
            print(confirmation)
            
            # Start message receiver thread for all client types
            receiver_thread = threading.Thread(target=self.receive_messages)
            receiver_thread.daemon = True
            receiver_thread.start()
            
            if self.client_type == "SUBSCRIBER":
                print("\n🎯 You are a SUBSCRIBER")
                print("Available commands:")
                print("  SUBSCRIBE <topic>    - Subscribe to a topic")
                print("  UNSUBSCRIBE <topic>  - Unsubscribe from a topic") 
                print("  LIST_TOPICS          - List available topics")
                print("  HELP                 - Show help")
                print("  terminate            - Disconnect")
                print("\nStart by subscribing to topics you're interested in!")
            
            elif self.client_type == "PUBLISHER":
                print(f"\n🎤 You are a PUBLISHER on topic '{self.topic}'")
                print("Type messages to send to all subscribers of your topic")
                print("Type 'terminate' to disconnect")
            
            print("\n> ", end='', flush=True)
            
            # Main input loop
            while True:
                try:
                    message = input()
                    
                    if message.strip().lower() == "terminate":
                        self.client_socket.sendall("terminate".encode('utf-8'))
                        break
                    else:
                        self.client_socket.sendall(message.encode('utf-8'))
                        
                except KeyboardInterrupt:
                    print("\nDisconnecting...")
                    self.client_socket.sendall("terminate".encode('utf-8'))
                    break
                        
        except ConnectionRefusedError:
            print(f"❌ Could not connect to {self.server_ip}:{self.server_port}")
            print("💡 Make sure the server is running!")
        except Exception as e:
            print(f"❌ Client error: {e}")
        finally:
            self.client_socket.close()
            print("🔌 Disconnected from server")

if __name__ == "__main__":
    # Handle command line arguments
    if len(sys.argv) < 4:
        print("Usage:")
        print("  For PUBLISHER: python client.py <SERVER_IP> <SERVER_PORT> PUBLISHER <TOPIC>")
        print("  For SUBSCRIBER: python client.py <SERVER_IP> <SERVER_PORT> SUBSCRIBER")
        sys.exit(1)
    
    try:
        server_ip = sys.argv[1]
        server_port = int(sys.argv[2])
        client_type = sys.argv[3].upper()
        topic = sys.argv[4] if len(sys.argv) >= 5 else None
        
        if client_type not in ["PUBLISHER", "SUBSCRIBER"]:
            raise ValueError("Client type must be PUBLISHER or SUBSCRIBER")
        
        if client_type == "PUBLISHER" and not topic:
            raise ValueError("Publisher must specify a topic")
        
        if not (1 <= server_port <= 65535):
            raise ValueError("Port must be between 1 and 65535")
        
        client = PubSubClient(server_ip, server_port, client_type, topic)
        client.start_client()
        
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)