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
    """Represents a generated room acting as a node in the dungeon tree."""
    def __init__(self, depth: int, parent=None):
        self.depth = depth
        self.parent = parent
        self.children = []  
        self.is_deadend = False  # Track if this room has no way down
        self.location = self._roll_table(LOCATIONS)
        self.detail = self._roll_table(DETAILS)
        self.event_history = [] 
        
        self.roll_event()

    def roll_event(self):
        """Rolls a new event and appends it to the room's history."""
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
        
        if getattr(self, 'is_deadend', False):
            output += "Status:   *** DEAD END (No paths lead deeper) ***\n"
            
        output += "Events that have occurred here:\n"
        
        for i, event in enumerate(self.event_history, 1):
            output += f"  [{i}] {event['desc']}\n"
            if event['encounter']:
                output += f"      *** {event['encounter']} ***\n"
        return output


class Game:
    """Manages the state, map tree, and game loop."""
    def __init__(self):
        self.root_room = None
        self.current_room = None
        self.status_message = ""

    def save_game(self):
        """Serializes the current game state to a local file."""
        with open(SAVE_FILE, "wb") as f:
            game_state = {
                "root_room": self.root_room,
                "current_room": self.current_room
            }
            pickle.dump(game_state, f)

    def load_game(self):
        """Deserializes the game state from a local file."""
        with open(SAVE_FILE, "rb") as f:
            game_state = pickle.load(f)
            self.root_room = game_state["root_room"]
            self.current_room = game_state["current_room"]

    def clear_screen(self):
        """Clears the terminal screen."""
        os.system('cls' if os.name == 'nt' else 'clear')

    def print_map(self):
        """Prints the map as a top-down tree, dynamically collapsing branches to fit the screen."""
        print("="*120)
        print(" DUNGEON TREE MAP ")
        print("="*120)

        if not self.root_room:
            return

        # 1. Assign sequential IDs globally
        room_ids = {}
        rooms_by_depth = {}
        queue = [self.root_room]
        current_id = 0
        
        while queue:
            node = queue.pop(0)
            room_ids[node] = current_id
            
            if node.depth not in rooms_by_depth:
                rooms_by_depth[node.depth] = []
            rooms_by_depth[node.depth].append(node)
            
            current_id += 1
            for child in node.children:
                queue.append(child)

        # 2. Calculate tree distances from the current room for smart pruning
        distances = {self.current_room: 0}
        q = [self.current_room]
        while q:
            curr = q.pop(0)
            neighbors = list(curr.children)
            if curr.parent:
                neighbors.append(curr.parent)
            for n in neighbors:
                if n not in distances:
                    distances[n] = distances[curr] + 1
                    q.append(n)

        # Active path from root to current room (must always remain expanded)
        active_path = set()
        curr = self.current_room
        while curr:
            active_path.add(curr)
            curr = curr.parent

        # 3. Dynamic build function that respects a visibility radius
        def build_tree_with_radius(radius):
            visible_nodes = set()

            def build_tree_lines(node):
                visible_nodes.add(node)
                prefix = ">>" if node is self.current_room else ""
                loc_abbr = node.location[:3].strip().capitalize()
                
                # Expand if it's on the active path OR within the 'radius' from current room
                is_expanded = (node in active_path) or (distances.get(node, 999) < radius)
                is_collapsed = bool(node.children) and not is_expanded
                
                collapse_marker = "+" if is_collapsed else ""
                deadend_marker = "*" if getattr(node, 'is_deadend', False) else ""
                
                # Format includes prefix, ID, abbreviation, and any status markers
                node_str = f"{prefix}[{room_ids[node]}:{loc_abbr}]{collapse_marker}{deadend_marker}"

                if not node.children or is_collapsed:
                    return [node_str], len(node_str) // 2

                child_blocks = []
                for child in node.children:
                    child_blocks.append(build_tree_lines(child))

                merged_lines = []
                current_x = 0
                adjusted_centers = []
                padding = 2

                max_h = max(len(lines) for lines, _ in child_blocks)

                for lines, center in child_blocks:
                    w = len(lines[0])
                    adjusted_centers.append(current_x + center)
                    for i in range(max_h):
                        line_content = lines[i] if i < len(lines) else " " * w
                        if len(merged_lines) <= i:
                            merged_lines.append(line_content)
                        else:
                            merged_lines[i] += (" " * padding) + line_content
                    current_x += w + padding

                current_x -= padding

                first_c = adjusted_centers[0]
                last_c = adjusted_centers[-1]
                parent_center = (first_c + last_c) // 2

                w_parent = len(node_str)
                parent_left = parent_center - w_parent // 2

                if parent_left < 0:
                    shift = -parent_left
                    parent_center += shift
                    first_c += shift
                    last_c += shift
                    for i in range(len(adjusted_centers)): 
                        adjusted_centers[i] += shift
                    current_x += shift
                    merged_lines = [(" " * shift) + line for line in merged_lines]

                # Recalculate parent_right AFTER any shifting occurs
                parent_right = parent_center - (w_parent // 2) + w_parent

                if parent_right > current_x:
                    current_x = parent_right

                branch_line = [" "] * current_x
                if len(adjusted_centers) == 1:
                    branch_line[adjusted_centers[0]] = "│"
                else:
                    for i in range(first_c, last_c + 1):
                        branch_line[i] = "─"
                    branch_line[first_c] = "┌"
                    branch_line[last_c] = "┐"
                    for c in adjusted_centers[1:-1]:
                        branch_line[c] = "┬"

                    if branch_line[parent_center] == "─":
                        branch_line[parent_center] = "┴"
                    elif branch_line[parent_center] == "┬":
                        branch_line[parent_center] = "┼"
                    elif branch_line[parent_center] == "┌":
                        branch_line[parent_center] = "├"
                    elif branch_line[parent_center] == "┐":
                        branch_line[parent_center] = "┤"

                branch_line_str = "".join(branch_line).rstrip()
                if len(branch_line_str) < current_x:
                    branch_line_str += " " * (current_x - len(branch_line_str))

                parent_line = [" "] * current_x
                p_start = parent_center - w_parent // 2
                for i, char in enumerate(node_str):
                    parent_line[p_start + i] = char
                parent_line_str = "".join(parent_line)

                padded_merged = []
                for line in merged_lines:
                    if len(line) < current_x:
                        padded_merged.append(line + " " * (current_x - len(line)))
                    else:
                        padded_merged.append(line)

                return [parent_line_str, branch_line_str] + padded_merged, parent_center
            
            lines, _ = build_tree_lines(self.root_room)
            return lines, visible_nodes

        # 4. Find the maximum radius that fits in the terminal width (118 characters)
        max_possible_dist = max(distances.values()) if distances else 0
        best_lines = []
        best_visible = set()
        
        # Start at max distance and shrink until the width drops below 118
        for radius in range(max_possible_dist + 1, -1, -1):
            lines, visible_nodes = build_tree_with_radius(radius)
            max_width = max((len(l) for l in lines), default=0)
            if max_width <= 118 or radius == 0:
                best_lines = lines
                best_visible = visible_nodes
                break

        # 5. Generate and print the visual tree
        print("TREE STRUCTURE (+ = Collapsed Branch, X = Dead End):\n")
        for line in best_lines:
            if len(line) < 120:
                print(line.center(120))
            else:
                print(line)

        # 6. Print the Room Legend (Only for visible nodes)
        print("\nVISIBLE ROOM LEGEND:")
        max_depth = max(rooms_by_depth.keys())
        for d in range(max_depth + 1):
            if d in rooms_by_depth:
                for node in rooms_by_depth[d]:
                    if node in best_visible:
                        indicator = ">>" if node is self.current_room else "  "
                        dead_str = " *** DEAD END ***" if getattr(node, 'is_deadend', False) else ""
                        print(f"{indicator} [{room_ids[node]:02d}] Lvl {node.depth:02d}: {node.get_abbreviated_summary()}{dead_str}")
        
        print("="*120)

    def _render_node(self, room, prefix="", is_last=True, is_root=True):
        """Recursively renders a node and its children with ASCII tree formatting."""
        indicator = ">>" if room is self.current_room else "  "
        room_summary = room.get_abbreviated_summary()
        
        # Determine the connector based on whether it's the root or a child
        if is_root:
            print(f"{indicator} Lvl {room.depth:02d}: {room_summary}")
        else:
            connector = "└── " if is_last else "├── "
            print(f"{prefix}{connector}{indicator} Lvl {room.depth:02d}: {room_summary}")
        
        # Prepare the prefix for the next level down
        if not is_root:
            new_prefix = prefix + ("    " if is_last else "│   ")
        else:
            new_prefix = prefix
            
        # Iterate over children and recursively call
        for i, child in enumerate(room.children):
            is_last_child = (i == len(room.children) - 1)
            self._render_node(child, new_prefix, is_last_child, is_root=False)

    def _select_child_room(self):
        """Prompts the user to select which branch to take down."""
        children = self.current_room.children
        if len(children) == 1:
            self.current_room = children[0]
            self.status_message = f"=> You proceed down the only path into the {self.current_room.location}.\n"
            return
        
        while True:
            print("\nPaths branching deeper from here:")
            for i, r in enumerate(children):
                print(f"  [{i+1}] {r.get_abbreviated_summary()}")
                
            choice = input(f"\nWhich path do you take? (1-{len(children)}): ").strip()
            
            if choice.isdigit() and 1 <= int(choice) <= len(children):
                self.current_room = children[int(choice) - 1]
                self.status_message = f"=> You head down branch {choice} into the {self.current_room.location}.\n"
                break
            else:
                print("Invalid choice. Please select a valid path number.")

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
                self.root_room = Room(0)
                self.current_room = self.root_room
                self.save_game()
        else:
            # First time startup
            print("Welcome to the Stygian Library Generator! Starting a new journey...\n")
            input("Press Enter to begin...")
            self.root_room = Room(0)
            self.current_room = self.root_room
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
            print(self.current_room)
            
            # Dynamically build user options
            options = []
            if not getattr(self.current_room, 'is_deadend', False):
                options.append("[D]own a layer")
            options.append("[U]p a layer")
            options.append("[S]tay (trigger new event)")
            options.append("[Q]uit")
            
            print("\nOptions: " + " | ".join(options))
            choice = input("What would you like to do? ").strip().upper()
            
            # Clear screen immediately after receiving input
            self.clear_screen()
            
            if choice == 'D':
                if getattr(self.current_room, 'is_deadend', False):
                    self.status_message = "=> This room is a dead end. There is no way down from here.\n"
                else:
                    # If we haven't explored down from this specific room yet, generate branches
                    if not self.current_room.children:
                        
                        # 1. Calculate global open frontiers (rooms that aren't dead ends and haven't generated children)
                        open_frontiers = 0
                        queue = [self.root_room]
                        while queue:
                            node = queue.pop(0)
                            if not getattr(node, 'is_deadend', False) and not node.children:
                                open_frontiers += 1
                            for child in node.children:
                                queue.append(child)

                        # 2. Generate the new branches
                        num_branches = random.randint(1, 3)
                        new_rooms = [Room(self.current_room.depth + 1, parent=self.current_room) for _ in range(num_branches)]
                        
                        # Apply a 30% chance for each new room to be a dead end
                        for r in new_rooms:
                            if random.random() < 0.30:
                                r.is_deadend = True
                        
                        # 3. Guarantee global traversability
                        # If ALL new rooms rolled as dead ends, we only intervene if this was the last viable path
                        if all(r.is_deadend for r in new_rooms):
                            if open_frontiers <= 1:
                                random.choice(new_rooms).is_deadend = False
                            
                        self.current_room.children = new_rooms
                        print(f"=> You find {num_branches} new paths leading deeper from this room...")
                    else:
                        print(f"=> You look at the paths you previously discovered leading deeper...")
                    
                    # Force player to pick which branch to enter
                    self._select_child_room()
                    self.clear_screen()
                    self.save_game()
                    
            elif choice == 'U':
                if self.current_room.parent is not None:
                    self.current_room = self.current_room.parent
                    self.status_message = f"=> You retrace your steps up to Layer {self.current_room.depth}...\n"
                    self.save_game()
                else:
                    self.status_message = "=> You are at the entrance (Layer 0). You cannot go up any further!\n"
                    
            elif choice == 'S':
                self.status_message = f"=> You linger in the {self.current_room.location}... Time passes, and a new event occurs.\n"
                self.current_room.roll_event()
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