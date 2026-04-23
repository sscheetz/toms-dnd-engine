import random
import os
import pickle

# ==========================================
# CONFIGURATION & ASCII ART
# ==========================================

SAVE_FILE = "stygian_save.pkl"

BANNER = r"""
  _________ __               .__               
 /   _____//  |_ ___.__. ____|__|____    ____  
 \_____  \\   __<   |  |/ ___\  \__  \  /    \ 
 /        \|  |  \___  / /_/  >  |/ __ \|   |  \
/_______  /|__|  / ____\___  /|__(____  /___|  /
        \/       \/   /_____/         \/     \/ 
             .____    ._____.                               
             |    |   |__\_ |______________ _______ ___.__.
             |    |   |  || __ \_  __ \__  \\_  __ <   |  |
             |    |___|  || \_\ \  | \// __ \|  | \/\___  |
             |_______ \__||___  /__|  (____  /__|   / ____|
                     \/       \/           \/       \/     
"""

# ==========================================
# GAME DATA TABLES
# ==========================================

LOCATIONS = {
    1: "Entrance Foyer", 2: "Catalogue of Contents", 3: "Help Desk", 4: "Reading Lounge",
    5: "Chained Lectern", 6: "Display Case", 7: "Ink Vats", 8: "Map Gallery",
    9: "Boiler-room", 10: "Auditorium", 34: "Sheol Computer" 
}

DETAILS = {
    1: "Empty", 2: "Treasure-pile", 3: "Notes", 4: "Oriental Rug", 
    5: "Candles", 6: "Webs", 7: "Fireplace", 8: "Lamp-Post",
    9: "Gas Lamps", 10: "Glass Tubes", 34: "Doorway Out"
}

VISITORS = {
    1: "A Black Librarian", 2: "D6 Visitors", 3: "A Giant Bookworm", 4: "D4 Red Librarians",
    5: "A Rust Moth", 6: "A Dust Elemental", 7: "A Lantern-Bearer", 8: "D6 Skeleton Crew",
    34: "A Conceptual Well"
}

INTRUDERS = {
    1: "A Black Librarian", 2: "D6+6 Tooth-wardens", 3: "A Giant Bookworm", 4: "D4 Red Librarians",
    5: "A Rust Moth", 6: "A Dust Elemental", 7: "A Lantern-Bearer", 8: "D4 Furious Books",
    34: "A Conceptual Well"
}

EVENTS = {
    1: {"desc": "Something turns up; it is unfriendly.", "encounter": "intruder"},
    2: {"desc": "Something turns up; it's merely curious.", "encounter": "visitor"},
    3: {"desc": "Something is disturbed while eating or reading.", "encounter": "intruder"},
    4: {"desc": "A fight or argument spills into the location.", "encounter": "intruder"},
    5: {"desc": "Something's territory is disturbed and it defends its lair.", "encounter": "intruder"},
    6: {"desc": "Something turns up, badly injured or lost.", "encounter": "visitor"},
    7: {"desc": "Something is returning to its home and is surprised to find PCs here.", "encounter": "intruder"},
    8: {"desc": "An unexpected gust of wind extinguishes exposed flames.", "encounter": None},
    9: {"desc": "The PCs become disoriented and lose track of their position.", "encounter": None},
    10: {"desc": "An ominous ticking can be heard from beneath the floorboards.", "encounter": None},
    11: {"desc": "Footprints or signs of passage are found.", "encounter": "visitor"},
    12: {"desc": "Something's empty home or office is found.", "encounter": None},
    13: {"desc": "A cache of hidden treasure is found under the floorboards!", "encounter": None},
    14: {"desc": "A cache of hidden treasure is found in a chest of drawers!", "encounter": None},
    15: {"desc": "An extraordinary book is found on one of the shelves!", "encounter": None},
    16: {"desc": "A set of detailed notes on the library's layout is found!", "encounter": None},
    17: {"desc": "A bookshelf swings out from the wall to reveal a secret passage!", "encounter": None},
    18: {"desc": "An ominous locked door is found.", "encounter": None},
    19: {"desc": "A spiral staircase is found behind one of the shelves!", "encounter": None},
    20: {"desc": "Behind the party, the bookshelves rearrange themselves!", "encounter": None}
}

# ==========================================
# CORE CLASSES
# ==========================================

class Room:
    """Represents a generated room at a specific depth."""
    def __init__(self, depth: int):
        self.depth = depth
        self.location = self._roll_table(LOCATIONS)
        self.detail = self._roll_table(DETAILS)
        self.event_history = [] 
        
        # Roll the initial event upon entering the room
        self.roll_event()

    def roll_event(self):
        """Rolls a new event and appends it to the room's history."""
        # Dynamically pick a random event from the EVENTS dictionary keys
        event_key = random.choice(list(EVENTS.keys()))
        event_data = EVENTS[event_key]
        
        event_entry = {
            "desc": event_data["desc"],
            "encounter": None
        }
        
        # Resolve Encounters based on event data
        if event_data["encounter"] == "visitor":
            event_entry["encounter"] = f"Visitor: {self._roll_table(VISITORS)}"
        elif event_data["encounter"] == "intruder":
            event_entry["encounter"] = f"Intruder: {self._roll_table(INTRUDERS)}"
            
        self.event_history.append(event_entry)

    def _roll_table(self, table: dict) -> str:
        """Picks a random element from the table, giving equal chance to all entries."""
        return random.choice(list(table.values()))
        
    def get_abbreviated_summary(self):
        """Returns a string of the room's current state for the map."""
        def truncate(text, length=15):
            return text[:length] + ".." if len(text) > length else text
            
        loc_abbr = truncate(self.location, 17)
        det_abbr = truncate(self.detail, 14)
        
        latest_event = self.event_history[-1]
        evt_str = latest_event["desc"]
        enc_str = latest_event["encounter"] if latest_event["encounter"] else "None"
            
        return f"{loc_abbr:<19} | {det_abbr:<16} | Evt: {evt_str} | Enc: {enc_str}"

    def __str__(self):
        output = f"\n--- ROOM AT LAYER {self.depth} ---\n"
        output += f"Location: {self.location}\n"
        output += f"Detail:   {self.detail}\n"
        output += "Events that have occurred here:\n"
        
        for i, event in enumerate(self.event_history, 1):
            output += f"  [{i}] {event['desc']}\n"
            if event['encounter']:
                output += f"      *** {event['encounter']} ***\n"
        return output


class Game:
    """Manages the state, map, and game loop."""
    def __init__(self):
        self.depth = 0
        self.room_idx = 0
        self.map = {}
        self.status_message = ""

    def save_game(self):
        """Serializes the current game state to a local file."""
        with open(SAVE_FILE, "wb") as f:
            game_state = {
                "depth": self.depth,
                "room_idx": self.room_idx,
                "map": self.map
            }
            pickle.dump(game_state, f)

    def load_game(self):
        """Deserializes the game state from a local file."""
        with open(SAVE_FILE, "rb") as f:
            game_state = pickle.load(f)
            self.depth = game_state.get("depth", 0)
            self.room_idx = game_state.get("room_idx", 0)
            self.map = game_state.get("map", {})

    def clear_screen(self):
        """Clears the terminal screen."""
        os.system('cls' if os.name == 'nt' else 'clear')

    def print_map(self):
        """Prints the multi-room abbreviated map."""
        print("="*120)
        print(" DUNGEON MAP ")
        print("="*120)
        for d in sorted(self.map.keys()):
            print(f"Lvl {d:02d}:")
            for i, room in enumerate(self.map[d]):
                # Highlight the exact room the player is in
                indicator = ">>" if (d == self.depth and i == self.room_idx) else "  "
                room_summary = room.get_abbreviated_summary()
                print(f"  {indicator} [{i+1}] {room_summary}")
        print("="*120)

    def _select_room(self):
        """Prompts the user to select a room on the current layer if there are multiple."""
        rooms = self.map[self.depth]
        if len(rooms) == 1:
            self.room_idx = 0
            return
        
        while True:
            print(f"\nAvailable rooms on Layer {self.depth}:")
            for i, r in enumerate(rooms):
                print(f"  [{i+1}] {r.location}")
                
            choice = input(f"\nWhich room do you enter? (1-{len(rooms)}): ").strip()
            
            if choice.isdigit() and 1 <= int(choice) <= len(rooms):
                self.room_idx = int(choice) - 1
                self.status_message = f"=> You enter the {rooms[self.room_idx].location}.\n"
                break
            else:
                print("Invalid choice. Please select a valid room number.")

    def play(self):
        self.clear_screen()
        print(BANNER)
        
        # Check for existing save file
        if os.path.exists(SAVE_FILE):
            choice = input("A saved game was found. Do you want to continue where you left off? (Y/N): ").strip().upper()
            if choice == 'Y':
                self.load_game()
                self.status_message = "=> Game loaded successfully.\n"
            else:
                self.status_message = "=> Starting a new game...\n"
                # Layer 0 starts with 1 room (entrance)
                self.map[self.depth] = [Room(self.depth)]
                self.save_game()
        else:
            # First time startup
            print("Welcome to the Stygian Library Generator! Starting a new journey...\n")
            input("Press Enter to begin...")
            self.map[self.depth] = [Room(self.depth)]
            self.save_game()

        self.clear_screen()
        
        while True:
            # Print the status message from the previous action
            if self.status_message:
                print(self.status_message)
                self.status_message = ""

            # Always display map at the top
            self.print_map()

            # Show current room
            current_room = self.map[self.depth][self.room_idx]
            print(current_room)
            
            # Get user action
            print("\nOptions: [D]own a layer | [U]p a layer | [S]tay (trigger new event) | [Q]uit")
            choice = input("What would you like to do? ").strip().upper()
            
            # Clear screen immediately after receiving input
            self.clear_screen()
            
            if choice == 'D':
                self.depth += 1
                if self.depth not in self.map:
                    num_rooms = random.randint(1, 3)
                    self.map[self.depth] = [Room(self.depth) for _ in range(num_rooms)]
                    print(f"=> You descend deeper. Layer {self.depth} branches into {num_rooms} paths...")
                else:
                    print(f"=> You descend to the previously explored Layer {self.depth}...")
                
                # Force player to pick which room to enter
                self._select_room()
                self.clear_screen()
                self.save_game()
                    
            elif choice == 'U':
                if self.depth > 0:
                    self.depth -= 1
                    print(f"=> You ascend back up to Layer {self.depth}...")
                    
                    # Force player to pick which room to enter
                    self._select_room()
                    self.clear_screen()
                    self.save_game()
                else:
                    self.status_message = "=> You are at layer 0. You cannot go up any further!\n"
                    
            elif choice == 'S':
                self.status_message = f"=> You linger in the {current_room.location}... Time passes, and a new event occurs.\n"
                current_room.roll_event()
                self.save_game()
                
            elif choice == 'Q':
                print("Thanks for playing! Your game has been saved.")
                break
            else:
                self.status_message = "=> Invalid choice. Please try again.\n"

# ==========================================
# EXECUTION
# ==========================================
if __name__ == "__main__":
    game = Game()
    game.play()