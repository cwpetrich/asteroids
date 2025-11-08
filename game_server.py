"""
Asteroids Multiplayer Game Server
Handles multiple client connections and game state synchronization
"""
import socket
import threading
import json
import time
import math
from typing import Dict, List
import random

class GameServer:
    def __init__(self, host='0.0.0.0', port=5555):
        self.host = host
        self.port = port
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.clients: Dict[int, socket.socket] = {}
        self.client_addresses: Dict[int, tuple] = {}
        self.client_threads: Dict[int, threading.Thread] = {}
        self.running = False
        self.player_id_counter = 0
        
        # Game state
        self.players: Dict[int, dict] = {}
        self.asteroids: List[dict] = []
        self.bullets: List[dict] = {}
        self.game_tick = 0
        
        # Game settings
        self.max_players = 10
        self.asteroid_count = 8
        self.screen_width = 800
        self.screen_height = 600
        
    def start(self):
        """Start the game server"""
        self.socket.bind((self.host, self.port))
        self.socket.listen(10)
        self.running = True
        print(f"Game Server started on {self.host}:{self.port}")
        print("Waiting for players to connect...")
        
        # Start game loop in separate thread
        game_thread = threading.Thread(target=self.game_loop, daemon=True)
        game_thread.start()
        
        # Accept client connections
        while self.running:
            try:
                client_socket, address = self.socket.accept()
                if len(self.clients) >= self.max_players:
                    client_socket.send(json.dumps({"type": "error", "message": "Server is full"}).encode())
                    client_socket.close()
                    continue
                
                player_id = self.player_id_counter
                self.player_id_counter += 1
                
                self.clients[player_id] = client_socket
                self.client_addresses[player_id] = address
                
                # Initialize player
                self.players[player_id] = {
                    "id": player_id,
                    "x": random.randint(100, self.screen_width - 100),
                    "y": random.randint(100, self.screen_height - 100),
                    "angle": 0,
                    "velocity_x": 0,
                    "velocity_y": 0,
                    "rotation": 0,
                    "thrust": False,
                    "alive": True,
                    "score": 0
                }
                
                print(f"Player {player_id} connected from {address}")
                
                # Send initial game state
                initial_state = {
                    "type": "init",
                    "player_id": player_id,
                    "screen_width": self.screen_width,
                    "screen_height": self.screen_height
                }
                init_message = json.dumps(initial_state) + "\n"
                client_socket.send(init_message.encode())
                print(f"Sent init message to player {player_id}: {init_message.strip()}")
                
                # Start client handler thread
                client_thread = threading.Thread(
                    target=self.handle_client,
                    args=(player_id,),
                    daemon=True
                )
                client_thread.start()
                self.client_threads[player_id] = client_thread
                
            except Exception as e:
                if self.running:
                    print(f"Error accepting connection: {e}")
    
    def handle_client(self, player_id: int):
        """Handle messages from a specific client"""
        client_socket = self.clients[player_id]
        
        while self.running and player_id in self.clients:
            try:
                data = client_socket.recv(1024)
                if not data:
                    break
                
                message = json.loads(data.decode())
                self.process_client_message(player_id, message)
                
            except json.JSONDecodeError:
                continue
            except Exception as e:
                print(f"Error handling client {player_id}: {e}")
                break
        
        # Client disconnected
        self.disconnect_player(player_id)
    
    def process_client_message(self, player_id: int, message: dict):
        """Process a message from a client"""
        msg_type = message.get("type")
        
        if msg_type == "input":
            # Update player input state
            if player_id in self.players:
                self.players[player_id]["rotation"] = message.get("rotation", 0)
                self.players[player_id]["thrust"] = message.get("thrust", False)
                if message.get("shoot", False):
                    self.create_bullet(player_id)
    
    def create_bullet(self, player_id: int):
        """Create a bullet fired by a player"""
        if player_id not in self.players:
            return
        
        player = self.players[player_id]
        if not player["alive"]:
            return
        
        # Calculate bullet position and velocity
        angle_rad = math.radians(player["angle"])
        bullet_speed = 10
        bullet_x = player["x"] + 20 * math.cos(angle_rad)
        bullet_y = player["y"] + 20 * math.sin(angle_rad)
        
        bullet = {
            "id": len(self.bullets),
            "player_id": player_id,
            "x": bullet_x,
            "y": bullet_y,
            "velocity_x": bullet_speed * math.cos(angle_rad),
            "velocity_y": bullet_speed * math.sin(angle_rad),
            "lifetime": 60  # frames
        }
        
        self.bullets[bullet["id"]] = bullet
    
    def game_loop(self):
        """Main game loop running on server"""
        # Initialize asteroids
        self.initialize_asteroids()
        
        while self.running:
            start_time = time.time()
            
            # Update game state
            self.update_game_state()
            
            # Broadcast game state to all clients
            self.broadcast_game_state()
            
            # Maintain ~60 FPS
            elapsed = time.time() - start_time
            sleep_time = max(0, (1.0 / 60.0) - elapsed)
            time.sleep(sleep_time)
            self.game_tick += 1
    
    def initialize_asteroids(self):
        """Initialize asteroids in the game"""
        self.asteroids = []
        for i in range(self.asteroid_count):
            asteroid = {
                "id": i,
                "x": random.randint(0, self.screen_width),
                "y": random.randint(0, self.screen_height),
                "velocity_x": random.uniform(-2, 2),
                "velocity_y": random.uniform(-2, 2),
                "size": random.choice([20, 30, 40]),
                "rotation": random.uniform(0, 360),
                "rotation_speed": random.uniform(-3, 3)
            }
            self.asteroids.append(asteroid)
    
    def update_game_state(self):
        """Update all game entities"""
        # Update players
        for player_id, player in self.players.items():
            if not player["alive"]:
                continue
            
            # Apply rotation
            player["angle"] += player["rotation"]
            player["angle"] %= 360
            
            # Apply thrust
            if player["thrust"]:
                angle_rad = math.radians(player["angle"])
                acceleration = 0.2
                player["velocity_x"] += acceleration * math.cos(angle_rad)
                player["velocity_y"] += acceleration * math.sin(angle_rad)
            
            # Apply friction
            player["velocity_x"] *= 0.98
            player["velocity_y"] *= 0.98
            
            # Update position
            player["x"] += player["velocity_x"]
            player["y"] += player["velocity_y"]
            
            # Wrap around screen
            player["x"] %= self.screen_width
            player["y"] %= self.screen_height
        
        # Update bullets
        bullets_to_remove = []
        for bullet_id, bullet in self.bullets.items():
            bullet["x"] += bullet["velocity_x"]
            bullet["y"] += bullet["velocity_y"]
            bullet["lifetime"] -= 1
            
            # Wrap around screen
            bullet["x"] %= self.screen_width
            bullet["y"] %= self.screen_height
            
            if bullet["lifetime"] <= 0:
                bullets_to_remove.append(bullet_id)
        
        for bullet_id in bullets_to_remove:
            del self.bullets[bullet_id]
        
        # Update asteroids
        for asteroid in self.asteroids:
            asteroid["x"] += asteroid["velocity_x"]
            asteroid["y"] += asteroid["velocity_y"]
            asteroid["rotation"] += asteroid["rotation_speed"]
            asteroid["rotation"] %= 360
            
            # Wrap around screen
            asteroid["x"] %= self.screen_width
            asteroid["y"] %= self.screen_height
        
        # Check collisions
        self.check_collisions()
    
    def check_collisions(self):
        """Check for collisions between game entities"""
        # Bullet-asteroid collisions
        bullets_to_remove = []
        asteroids_to_remove = []
        
        for bullet_id, bullet in list(self.bullets.items()):
            for asteroid in self.asteroids:
                dx = bullet["x"] - asteroid["x"]
                dy = bullet["y"] - asteroid["y"]
                distance = (dx*dx + dy*dy) ** 0.5
                
                if distance < asteroid["size"]:
                    # Hit!
                    bullets_to_remove.append(bullet_id)
                    asteroids_to_remove.append(asteroid["id"])
                    
                    # Award points
                    if bullet["player_id"] in self.players:
                        self.players[bullet["player_id"]]["score"] += 100
        
        for bullet_id in bullets_to_remove:
            if bullet_id in self.bullets:
                del self.bullets[bullet_id]
        
        for asteroid_id in asteroids_to_remove:
            self.asteroids = [a for a in self.asteroids if a["id"] != asteroid_id]
            # Create new asteroid if needed
            if len(self.asteroids) < self.asteroid_count:
                self.asteroids.append({
                    "id": len(self.asteroids),
                    "x": random.randint(0, self.screen_width),
                    "y": random.randint(0, self.screen_height),
                    "velocity_x": random.uniform(-2, 2),
                    "velocity_y": random.uniform(-2, 2),
                    "size": random.choice([20, 30, 40]),
                    "rotation": random.uniform(0, 360),
                    "rotation_speed": random.uniform(-3, 3)
                })
        
        # Player-asteroid collisions
        for player_id, player in self.players.items():
            if not player["alive"]:
                continue
            
            for asteroid in self.asteroids:
                dx = player["x"] - asteroid["x"]
                dy = player["y"] - asteroid["y"]
                distance = (dx*dx + dy*dy) ** 0.5
                
                if distance < asteroid["size"] + 15:
                    # Player hit!
                    player["alive"] = False
                    break
    
    def broadcast_game_state(self):
        """Send current game state to all connected clients"""
        game_state = {
            "type": "game_state",
            "players": list(self.players.values()),
            "asteroids": self.asteroids,
            "bullets": list(self.bullets.values()),
            "tick": self.game_tick
        }
        
        message = json.dumps(game_state) + "\n"
        
        # Send to all clients
        disconnected_players = []
        for player_id, client_socket in self.clients.items():
            try:
                client_socket.send(message.encode())
            except Exception as e:
                print(f"Error sending to player {player_id}: {e}")
                disconnected_players.append(player_id)
        
        # Clean up disconnected players
        for player_id in disconnected_players:
            self.disconnect_player(player_id)
    
    def disconnect_player(self, player_id: int):
        """Handle player disconnection"""
        if player_id in self.clients:
            try:
                self.clients[player_id].close()
            except:
                pass
            
            del self.clients[player_id]
            if player_id in self.client_addresses:
                del self.client_addresses[player_id]
            if player_id in self.players:
                del self.players[player_id]
            
            print(f"Player {player_id} disconnected")
    
    def stop(self):
        """Stop the server"""
        self.running = False
        for client_socket in self.clients.values():
            try:
                client_socket.close()
            except:
                pass
        self.socket.close()
        print("Server stopped")

if __name__ == "__main__":
    import sys
    
    host = '0.0.0.0'
    port = 5555
    
    if len(sys.argv) > 1:
        port = int(sys.argv[1])
    
    server = GameServer(host, port)
    try:
        server.start()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.stop()

