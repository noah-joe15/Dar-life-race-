# database.py
import os
import uuid
import string
import random
from supabase import create_client, Client
from dotenv import load_dotenv

# Load environment variables from a .env file
load_dotenv()

# Initialize Supabase Client
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("Missing SUPABASE_URL or SUPABASE_KEY in .env file")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

def generate_invite_code():
    """Generates a 6-character alphanumeric invite code."""
    chars = string.ascii_uppercase + string.digits
    return ''.join(random.choice(chars) for _ in range(6))

def create_lobby(host_phone: str, lobby_name: str, is_public: bool = True):
    """Creates a new lobby in the database."""
    invite_code = generate_invite_code()
    
    data = {
        "name": lobby_name,
        "host_phone": host_phone,
        "invite_code": invite_code,
        "is_public": is_public,
        "player_count": 1,
        "max_players": 10
    }
    
    response = supabase.table("lobbies").insert(data).execute()
    return response.data[0] if response.data else None

def get_discoverable_lobbies():
    """Fetches all public lobbies that are not full."""
    response = supabase.table("lobbies") \
        .select("*") \
        .eq("is_public", True) \
        .lt("player_count", 10) \
        .execute()
    return response.data

def get_lobby_by_invite_code(invite_code: str):
    """Fetches a specific lobby using its invite code."""
    response = supabase.table("lobbies") \
        .select("*") \
        .eq("invite_code", invite_code.upper()) \
        .execute()
    return response.data[0] if response.data else None

def join_lobby(lobby_id: str, player_phone: str):
    """Adds a player to a lobby and increments the player count."""
    # First, check if lobby is full
    lobby = supabase.table("lobbies").select("player_count", "max_players").eq("id", lobby_id).execute()
    if not lobby.data or lobby.data[0]["player_count"] >= lobby.data[0]["max_players"]:
        return False, "Lobby is full"

    # Increment player count
    supabase.table("lobbies").update({
        "player_count": lobby.data[0]["player_count"] + 1
    }).eq("id", lobby_id).execute()
    
    # Add player to lobby_players table
    supabase.table("lobby_players").insert({
        "lobby_id": lobby_id,
        "player_phone": player_phone
    }).execute()
    
    return True, "Joined successfully"

def leave_lobby(lobby_id: str, player_phone: str):
    """Removes a player from a lobby and decrements the player count."""
    supabase.table("lobby_players").delete().eq("lobby_id", lobby_id).eq("player_phone", player_phone).execute()
    
    # Decrement player count safely
    lobby = supabase.table("lobbies").select("player_count").eq("id", lobby_id).execute()
    if lobby.data and lobby.data[0]["player_count"] > 0:
        supabase.table("lobbies").update({
            "player_count": lobby.data[0]["player_count"] - 1
        }).eq("id", lobby_id).execute()
