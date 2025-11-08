# Asteroids Multiplayer Game

A multiplayer Asteroids game built with Python and pygame, supporting LAN multiplayer with up to 10 players.

## Features

- **Multiplayer Support**: Play with 3+ players simultaneously
- **LAN Networking**: Connect players over local network
- **Classic Asteroids Gameplay**: 
  - Spaceship movement with rotation and thrust
  - Shoot asteroids to earn points
  - Avoid collisions with asteroids
  - Screen wrapping

## Requirements

- Python 3.7 or higher
- pygame 2.5.2

## Installation

1. Install the required dependencies:
```bash
pip install -r requirements.txt
```

## Running the Game

### Starting the Server

On one machine (or the host machine), start the game server:

```bash
python game_server.py [port]
```

Default port is 5555. The server will listen on all network interfaces (0.0.0.0), making it accessible on your LAN.

**Note**: To find your server's IP address:
- Windows: Run `ipconfig` in Command Prompt and look for "IPv4 Address"
- Linux/Mac: Run `ifconfig` or `ip addr` and look for your network interface IP

### Starting Clients

On each player's machine, start the game client:

```bash
python game_client.py [server_host] [server_port]
```

Examples:
- Connect to localhost: `python game_client.py`
- Connect to server at 192.168.1.100: `python game_client.py 192.168.1.100`
- Connect with custom port: `python game_client.py 192.168.1.100 5555`

## Controls

- **Arrow Keys** or **WASD**: 
  - Left/Right (A/D): Rotate ship
  - Up (W): Thrust forward
- **Space**: Shoot bullets

## Gameplay

- Use thrust and rotation to navigate your spaceship
- Shoot asteroids to destroy them and earn points (100 points per asteroid)
- Avoid colliding with asteroids or you'll be eliminated
- The game supports up to 10 players simultaneously
- When asteroids are destroyed, new ones spawn to maintain challenge

## Network Setup

For LAN play:
1. Ensure all machines are on the same local network
2. Start the server on one machine
3. Note the server machine's IP address
4. Start clients on other machines, connecting to the server's IP address
5. Make sure firewall allows connections on the server port (default 5555)

## Troubleshooting

- **Connection refused**: Check that the server is running and the IP address/port are correct
- **Can't connect from other machines**: 
  - Verify firewall settings allow connections on the server port
  - Ensure all machines are on the same network
  - Try using the server's local IP address instead of localhost/127.0.0.1

## Architecture

- **game_server.py**: Handles all game logic, client connections, and state synchronization
- **game_client.py**: Handles rendering, input, and network communication with the server

The game uses a client-server architecture where the server is authoritative for all game state, ensuring fair and synchronized gameplay.

