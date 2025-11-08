"""
Asteroids Multiplayer Game Client
Handles rendering, input, and network communication
"""
import pygame
import socket
import json
import threading
import math
from typing import Dict, List, Optional

class GameClient:
    def __init__(self, server_host='localhost', server_port=5555):
        self.server_host = server_host
        self.server_port = server_port
        self.socket: Optional[socket.socket] = None
        self.player_id: Optional[int] = None
        self.connected = False
        self.running = False
        
        # Game state
        self.players: Dict[int, dict] = {}
        self.asteroids: List[dict] = []
        self.bullets: List[dict] = []
        self.screen_width = 800
        self.screen_height = 600
        
        # Input state
        self.rotation = 0
        self.thrust = False
        self.shoot = False
        self.last_shoot_time = 0
        self.shoot_cooldown = 0.3  # seconds
        
        # Pygame setup
        pygame.init()
        self.screen = pygame.display.set_mode((self.screen_width, self.screen_height))
        pygame.display.set_caption("Asteroids Multiplayer")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)
        
        # Ensure window is visible
        pygame.display.flip()
        
    def connect(self):
        """Connect to the game server"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(5.0)  # Set timeout to prevent hanging
            self.socket.connect((self.server_host, self.server_port))
            self.socket.settimeout(None)  # Remove timeout after connection
            self.connected = True
            
            print(f"Connected to server at {self.server_host}:{self.server_port}")
            print("Waiting for initialization message...")
            
            # Start receiving thread
            receive_thread = threading.Thread(target=self.receive_messages, daemon=True)
            receive_thread.start()
            
            # Give the receive thread a moment to start
            import time
            time.sleep(0.1)
            
            return True
        except Exception as e:
            print(f"Failed to connect to server: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def receive_messages(self):
        """Receive messages from server in separate thread"""
        buffer = ""
        print("Receive thread started")
        message_count = 0
        while self.connected and self.socket:
            try:
                print(f"Waiting to receive data (attempt {message_count + 1})...")
                data = self.socket.recv(4096)
                if not data:
                    print("No data received, connection closed")
                    break
                
                print(f"Received {len(data)} bytes of data")
                buffer += data.decode('utf-8', errors='ignore')
                print(f"Buffer now contains: {repr(buffer[:200])}")
                
                # Process complete messages (separated by newlines)
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    line = line.strip()
                    if not line:
                        continue
                    
                    print(f"Processing message: {line[:100]}")
                    message_count += 1
                    try:
                        message = json.loads(line)
                        print(f"Parsed message type: {message.get('type')}")
                        self.process_server_message(message)
                    except json.JSONDecodeError as e:
                        print(f"Failed to parse message: {line[:100]}... Error: {e}")
                        continue
                
            except socket.timeout:
                # Timeout is OK, just continue
                print("Socket timeout, continuing...")
                continue
            except Exception as e:
                if self.connected:
                    print(f"Error receiving message: {e}")
                    import traceback
                    traceback.print_exc()
                break
        
        print("Receive thread ending")
        self.connected = False
    
    def process_server_message(self, message: dict):
        """Process a message from the server"""
        try:
            msg_type = message.get("type")
            print(f"Processing message type: {msg_type}")
            
            if msg_type == "init":
                print("Processing init message...")
                self.player_id = message.get("player_id")
                self.screen_width = message.get("screen_width", 800)
                self.screen_height = message.get("screen_height", 600)
                print(f"Setting player_id={self.player_id}, screen={self.screen_width}x{self.screen_height}")
                # Don't call pygame.display.set_mode from a thread - just update the dimensions
                # The screen was already created in __init__, we'll resize it in the main thread if needed
                if self.screen_width != self.screen.get_width() or self.screen_height != self.screen.get_height():
                    print(f"Screen size mismatch, will resize in main thread")
                print(f"Initialized as player {self.player_id}")
            
            elif msg_type == "game_state":
                print("Processing game_state message...")
                self.players = {p["id"]: p for p in message.get("players", [])}
                self.asteroids = message.get("asteroids", [])
                self.bullets = message.get("bullets", [])
                print(f"Updated game state: {len(self.players)} players, {len(self.asteroids)} asteroids, {len(self.bullets)} bullets")
            else:
                print(f"Received unknown message type: {msg_type}")
                print(f"Message content: {message}")
        except Exception as e:
            print(f"Error processing server message: {e}")
            import traceback
            traceback.print_exc()
    
    def send_input(self):
        """Send input state to server"""
        if not self.connected or not self.socket:
            return
        
        import time
        current_time = time.time()
        should_shoot = self.shoot and (current_time - self.last_shoot_time) > self.shoot_cooldown
        
        if should_shoot:
            self.last_shoot_time = current_time
        
        message = {
            "type": "input",
            "rotation": self.rotation,
            "thrust": self.thrust,
            "shoot": should_shoot
        }
        
        try:
            self.socket.send(json.dumps(message).encode())
        except:
            pass
    
    def handle_input(self):
        """Handle keyboard input"""
        keys = pygame.key.get_pressed()
        
        # Rotation
        self.rotation = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.rotation = -5
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.rotation = 5
        
        # Thrust
        self.thrust = keys[pygame.K_UP] or keys[pygame.K_w]
        
        # Shoot
        self.shoot = keys[pygame.K_SPACE]
    
    def draw_ship(self, player: dict, is_self: bool = False):
        """Draw a spaceship"""
        if not player.get("alive", True):
            return
        
        x, y = int(player["x"]), int(player["y"])
        angle = player["angle"]
        
        # Ship shape (triangle)
        points = []
        angle_rad = math.radians(angle)
        
        # Nose
        nose_x = x + 15 * math.cos(angle_rad)
        nose_y = y + 15 * math.sin(angle_rad)
        points.append((nose_x, nose_y))
        
        # Left point (120 degrees from nose)
        left_angle = angle_rad + math.radians(120)
        left_x = x + 10 * math.cos(left_angle)
        left_y = y + 10 * math.sin(left_angle)
        points.append((left_x, left_y))
        
        # Right point (120 degrees from nose, other direction)
        right_angle = angle_rad - math.radians(120)
        right_x = x + 10 * math.cos(right_angle)
        right_y = y + 10 * math.sin(right_angle)
        points.append((right_x, right_y))
        
        # Draw ship
        color = (0, 255, 0) if is_self else (255, 255, 255)
        pygame.draw.polygon(self.screen, color, points)
        pygame.draw.polygon(self.screen, (255, 255, 255), points, 2)
        
        # Draw thrust
        if player.get("thrust", False):
            thrust_x = x - 10 * math.cos(angle_rad)
            thrust_y = y - 10 * math.sin(angle_rad)
            pygame.draw.circle(self.screen, (255, 200, 0), (int(thrust_x), int(thrust_y)), 3)
    
    def draw_asteroid(self, asteroid: dict):
        """Draw an asteroid"""
        x, y = int(asteroid["x"]), int(asteroid["y"])
        size = asteroid["size"]
        
        # Draw as a circle with some detail
        pygame.draw.circle(self.screen, (150, 150, 150), (x, y), size)
        pygame.draw.circle(self.screen, (200, 200, 200), (x, y), size, 2)
        
        # Add some detail
        angle_rad = math.radians(asteroid["rotation"])
        for i in range(4):
            detail_angle = angle_rad + (i * math.pi / 2)
            detail_x = x + (size * 0.7) * math.cos(detail_angle)
            detail_y = y + (size * 0.7) * math.sin(detail_angle)
            pygame.draw.circle(self.screen, (100, 100, 100), (int(detail_x), int(detail_y)), 3)
    
    def draw_bullet(self, bullet: dict):
        """Draw a bullet"""
        x, y = int(bullet["x"]), int(bullet["y"])
        pygame.draw.circle(self.screen, (255, 255, 0), (x, y), 3)
    
    def draw_hud(self):
        """Draw heads-up display"""
        # Show connection status if not initialized
        if self.player_id is None:
            status_text = self.small_font.render("Connecting...", True, (255, 255, 255))
            text_rect = status_text.get_rect(center=(self.screen_width // 2, self.screen_height // 2))
            self.screen.blit(status_text, text_rect)
            return
        
        if self.player_id not in self.players:
            status_text = self.small_font.render("Waiting for game state...", True, (255, 255, 255))
            text_rect = status_text.get_rect(center=(self.screen_width // 2, self.screen_height // 2))
            self.screen.blit(status_text, text_rect)
            return
        
        player = self.players[self.player_id]
        
        # Score
        score_text = self.small_font.render(f"Score: {player.get('score', 0)}", True, (255, 255, 255))
        self.screen.blit(score_text, (10, 10))
        
        # Players count
        alive_count = sum(1 for p in self.players.values() if p.get("alive", True))
        players_text = self.small_font.render(f"Players: {alive_count}/{len(self.players)}", True, (255, 255, 255))
        self.screen.blit(players_text, (10, 35))
        
        # Game over message
        if not player.get("alive", True):
            game_over_text = self.font.render("GAME OVER", True, (255, 0, 0))
            text_rect = game_over_text.get_rect(center=(self.screen_width // 2, self.screen_height // 2))
            self.screen.blit(game_over_text, text_rect)
            
            restart_text = self.small_font.render("Press ESC to quit", True, (255, 255, 255))
            restart_rect = restart_text.get_rect(center=(self.screen_width // 2, self.screen_height // 2 + 40))
            self.screen.blit(restart_text, restart_rect)
    
    def draw(self):
        """Draw the game"""
        self.screen.fill((0, 0, 0))
        
        # Draw asteroids
        for asteroid in self.asteroids:
            self.draw_asteroid(asteroid)
        
        # Draw bullets
        for bullet in self.bullets:
            self.draw_bullet(bullet)
        
        # Draw players
        for player_id, player in self.players.items():
            is_self = (player_id == self.player_id)
            self.draw_ship(player, is_self)
        
        # Draw HUD
        self.draw_hud()
        
        pygame.display.flip()
    
    def run(self):
        """Main game loop"""
        print("Starting client...")
        print(f"Attempting to connect to {self.server_host}:{self.server_port}")
        
        if not self.connect():
            print("Failed to connect to server. Exiting.")
            pygame.quit()
            return
        
        self.running = True
        print("Entering game loop...")
        import sys
        sys.stdout.flush()
        
        loop_count = 0
        try:
            while self.running:
                loop_count += 1
                if loop_count % 60 == 0:  # Print every second
                    print(f"Game loop running... (loop {loop_count}, player_id={self.player_id}, players={len(self.players)})")
                    sys.stdout.flush()
                
                # Handle events - this is critical for window responsiveness
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        print("Quit event received")
                        self.running = False
                    elif event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_ESCAPE:
                            print("ESC pressed, exiting...")
                            self.running = False
                
                # Handle input
                self.handle_input()
                self.send_input()
                
                # Draw - always draw something to keep window responsive
                self.draw()
                
                # Cap at 60 FPS - this also processes events
                self.clock.tick(60)
        except Exception as e:
            print(f"Error in game loop: {e}")
            import traceback
            traceback.print_exc()
        finally:
            # Cleanup
            print("Cleaning up...")
            self.connected = False
            if self.socket:
                try:
                    self.socket.close()
                except:
                    pass
            pygame.quit()
            print("Disconnected from server")

if __name__ == "__main__":
    import sys
    
    server_host = 'localhost'
    server_port = 5555
    
    if len(sys.argv) > 1:
        server_host = sys.argv[1]
    if len(sys.argv) > 2:
        server_port = int(sys.argv[2])
    
    client = GameClient(server_host, server_port)
    client.run()

