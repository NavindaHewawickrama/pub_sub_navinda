import socket
import sys

def start_client(server_ip, server_port):
    """Connect to server and handle user input"""
    # Create socket
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    
    try:
        # Connect to server
        client_socket.connect((server_ip, server_port))
        print(f"✅ Connected to server at {server_ip}:{server_port}")
        print("💬 Start typing messages (type 'terminate' to quit):")
        
        while True:
            # Get user input
            message = input("> ")
            
            # Send message to server
            client_socket.sendall(message.encode('utf-8'))
            
            # Check for termination
            if message.strip().lower() == "terminate":
                print("👋 Disconnecting from server...")
                break
                
    except ConnectionRefusedError:
        print(f"❌ Could not connect to {server_ip}:{server_port}")
        print("💡 Make sure the server is running!")
    except Exception as e:
        print(f"❌ Client error: {e}")
    finally:
        client_socket.close()
        print("🔌 Connection closed")

if __name__ == "__main__":
    # Check command line arguments
    if len(sys.argv) != 3:
        print("Usage: python client.py <SERVER_IP> <SERVER_PORT>")
        sys.exit(1)
    
    try:
        server_ip = sys.argv[1]
        server_port = int(sys.argv[2])
        
        if not (1 <= server_port <= 65535):
            raise ValueError("Port must be between 1 and 65535")
        
        start_client(server_ip, server_port)
        
    except ValueError as e:
        print(f"Invalid port: {e}")
        sys.exit(1)