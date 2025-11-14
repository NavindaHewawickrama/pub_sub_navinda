import socket
import sys
import threading

class PubSubServer:
    def __init__(self):
        # Data structures for topic management
        self.topics = {}  # {topic_name: [list of subscriber sockets]}
        self.publishers = {}  # {publisher_socket: topic}
        self.subscribers = {}  # {subscriber_socket: set_of_topics}
        self.lock = threading.Lock()
        
        # Supported commands
        self.commands = {
            "SUBSCRIBE", "UNSUBSCRIBE", "PUBLISH", "LIST_TOPICS", "HELP"
        }

    def handle_client(self, client_socket, address):
        """Handle individual client connections with topic-based Pub/Sub"""
        client_type = None
        client_topic = None
        
        try:
            # First message from client should be their type and topic
            initial_message = client_socket.recv(1024).decode('utf-8')
            
            if not initial_message:
                return
                
            # Parse client initialization (format: "TYPE:PUBLISHER:TOPIC_A" or "TYPE:SUBSCRIBER")
            if initial_message.startswith("TYPE:"):
                parts = initial_message.split(":")
                if len(parts) >= 2:
                    client_type = parts[1].upper()
                    
                    # Handle publisher with topic
                    if client_type == "PUBLISHER" and len(parts) >= 3:
                        client_topic = parts[2]
                        with self.lock:
                            self.publishers[client_socket] = client_topic
                            if client_topic not in self.topics:
                                self.topics[client_topic] = []
                        print(f"🔗 New PUBLISHER connected from {address} on topic '{client_topic}'")
                        client_socket.sendall(f"✅ Connected as PUBLISHER on topic '{client_topic}'".encode('utf-8'))
                    
                    # Handle subscriber (can subscribe to multiple topics later)
                    elif client_type == "SUBSCRIBER":
                        with self.lock:
                            self.subscribers[client_socket] = set()
                        print(f"🔗 New SUBSCRIBER connected from {address}")
                        welcome_msg = "✅ Connected as SUBSCRIBER\nAvailable commands:\n"
                        welcome_msg += "SUBSCRIBE <topic> - Subscribe to a topic\n"
                        welcome_msg += "UNSUBSCRIBE <topic> - Unsubscribe from a topic\n"
                        welcome_msg += "LIST_TOPICS - List all available topics\n"
                        welcome_msg += "HELP - Show this help message\n"
                        welcome_msg += "terminate - Disconnect from server"
                        client_socket.sendall(welcome_msg.encode('utf-8'))
                    else:
                        client_socket.sendall("❌ Invalid client type or missing topic for publisher".encode('utf-8'))
                        return
                else:
                    client_socket.sendall("❌ Invalid initialization format".encode('utf-8'))
                    return
            else:
                client_socket.sendall("❌ Invalid client handshake".encode('utf-8'))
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
                
                # Handle publisher messages
                if client_type == "PUBLISHER":
                    if message.lower() != "terminate":
                        self.handle_publisher_message(client_socket, message)
                
                # Handle subscriber commands
                elif client_type == "SUBSCRIBER":
                    self.handle_subscriber_command(client_socket, message)
                    
        except Exception as e:
            print(f"Error with {client_type} {address}: {e}")
        finally:
            # Clean up client data
            with self.lock:
                if client_socket in self.publishers:
                    topic = self.publishers[client_socket]
                    del self.publishers[client_socket]
                    print(f"Removed publisher from topic '{topic}'")
                
                if client_socket in self.subscribers:
                    # Remove subscriber from all topics
                    for topic, subscribers in self.topics.items():
                        if client_socket in subscribers:
                            subscribers.remove(client_socket)
                    del self.subscribers[client_socket]
                    print(f"Removed subscriber from all topics")
            
            client_socket.close()
            print(f"{client_type} disconnected from {address}")

    def handle_publisher_message(self, publisher_socket, message):
        """Handle message from publisher and broadcast to topic subscribers"""
        with self.lock:
            if publisher_socket not in self.publishers:
                publisher_socket.sendall("❌ You are not registered as a publisher".encode('utf-8'))
                return
            
            topic = self.publishers[publisher_socket]
            formatted_message = f"[{topic}] {message}"
            
            # Send to all subscribers of this topic
            disconnected_subscribers = []
            
            if topic in self.topics:
                for subscriber_socket in self.topics[topic]:
                    try:
                        subscriber_socket.sendall(formatted_message.encode('utf-8'))
                    except:
                        disconnected_subscribers.append(subscriber_socket)
                
                # Clean up disconnected subscribers
                for subscriber_socket in disconnected_subscribers:
                    self.topics[topic].remove(subscriber_socket)
                    if subscriber_socket in self.subscribers:
                        self.subscribers[subscriber_socket].discard(topic)
            
            print(f"Broadcast message to {len(self.topics.get(topic, []))} subscribers on topic '{topic}'")

    def handle_subscriber_command(self, subscriber_socket, command):
        """Handle commands from subscriber"""
        command = command.strip().upper()
        
        if command == "TERMINATE":
            return
            
        parts = command.split()
        if not parts:
            subscriber_socket.sendall("❌ Empty command".encode('utf-8'))
            return
        
        cmd = parts[0]
        
        with self.lock:
            if cmd == "SUBSCRIBE" and len(parts) >= 2:
                topic = parts[1]
                if topic not in self.topics:
                    self.topics[topic] = []
                
                if subscriber_socket not in self.topics[topic]:
                    self.topics[topic].append(subscriber_socket)
                    self.subscribers[subscriber_socket].add(topic)
                    subscriber_socket.sendall(f"✅ Subscribed to topic '{topic}'".encode('utf-8'))
                    print(f"Subscriber {subscriber_socket.getpeername()} subscribed to '{topic}'")
                else:
                    subscriber_socket.sendall(f"ℹ️ Already subscribed to topic '{topic}'".encode('utf-8'))
            
            elif cmd == "UNSUBSCRIBE" and len(parts) >= 2:
                topic = parts[1]
                if topic in self.topics and subscriber_socket in self.topics[topic]:
                    self.topics[topic].remove(subscriber_socket)
                    self.subscribers[subscriber_socket].discard(topic)
                    subscriber_socket.sendall(f"✅ Unsubscribed from topic '{topic}'".encode('utf-8'))
                    print(f"Subscriber {subscriber_socket.getpeername()} unsubscribed from '{topic}'")
                else:
                    subscriber_socket.sendall(f"❌ Not subscribed to topic '{topic}'".encode('utf-8'))
            
            elif cmd == "LIST_TOPICS":
                if self.topics:
                    topic_list = "Available topics:\n" + "\n".join([f"- {topic} ({len(subscribers)} subscribers)" 
                                                                  for topic, subscribers in self.topics.items() 
                                                                  if subscribers])
                    subscriber_socket.sendall(topic_list.encode('utf-8'))
                else:
                    subscriber_socket.sendall("No active topics available".encode('utf-8'))
            
            elif cmd == "HELP":
                help_msg = "Available commands:\n"
                help_msg += "SUBSCRIBE <topic> - Subscribe to a topic\n"
                help_msg += "UNSUBSCRIBE <topic> - Unsubscribe from a topic\n"
                help_msg += "LIST_TOPICS - List all available topics\n"
                help_msg += "HELP - Show this help message\n"
                help_msg += "terminate - Disconnect from server"
                subscriber_socket.sendall(help_msg.encode('utf-8'))
            
            else:
                subscriber_socket.sendall("❌ Unknown command. Type HELP for available commands".encode('utf-8'))

    def start_server(self, port):
        """Start the server and listen for connections"""
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
        try:
            server_socket.bind(('0.0.0.0', port))
            server_socket.listen(5)
            
            print(f"🚀 Topic-based Pub/Sub Server started on port {port}")
            print("📡 Waiting for Publishers and Subscribers...")
            print("💡 Publishers: python client.py <IP> <PORT> PUBLISHER <TOPIC>")
            print("💡 Subscribers: python client.py <IP> <PORT> SUBSCRIBER")
            print("💡 Subscribers can use SUBSCRIBE, UNSUBSCRIBE, LIST_TOPICS commands")
            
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
            print("\n🛑 Server shutdown requested")
        except Exception as e:
            print(f"❌ Server error: {e}")
        finally:
            server_socket.close()
            print("👋 Server closed")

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