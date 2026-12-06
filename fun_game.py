"""Golf (6-card) card game with a tkinter interface.

Play against the computer over 3 or 9 holes. Lowest total score wins.
Run with:  python fun_game.py
"""

import random
import tkinter as tk
from tkinter import messagebox, simpledialog

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
SUITS = ["\u2660", "\u2665", "\u2666", "\u2663"]  # spade, heart, diamond, club
RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]

# Dictionary mapping each rank to its point value in Golf
CARD_VALUES = {
    "A": 1, "2": -2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 7,
    "8": 8, "9": 9, "10": 10, "J": 10, "Q": 10, "K": 0,
}

# Cards are laid out in 2 rows x 3 columns (index = row * 3 + column).
# These index pairs are the vertical columns that can match.
COLUMNS = [(0, 3), (1, 4), (2, 5)]

PLAYERS = ["You", "Computer"]
SCORE_FILE = "golf_scores.txt"

RULES_TEXT = """GOAL
Finish with the LOWEST total score after all holes.

SETUP
Each player gets 6 cards in a 2 x 3 grid, all face down.
At the start of each hole, flip over any 2 of your cards.

YOUR TURN
1. Draw the top card of the DECK or take the top card of the DISCARD pile.
2. If you took the discard card, you must swap it with one of your 6 cards.
3. If you drew from the deck, you may either:
     a) swap it with one of your 6 cards, or
     b) press 'Discard Held Card' and then flip one face-down card.
   The card you replace goes onto the discard pile (face up).

ENDING A HOLE
When a player has all 6 cards face up, the other player gets
one final turn, and then the hole ends.

SCORING (per card)
Ace = 1      2 = -2      3 to 10 = face value
Jack = 10    Queen = 10  King = 0
If both cards in a column have the SAME rank, that column scores 0.

TIPS
Kings and 2s are great. Matching columns cancel out big cards!
"""


# ---------------------------------------------------------------------------
# Game logic (no GUI code here so it is easy to test)
# ---------------------------------------------------------------------------
def build_deck():
    """Return a new shuffled 52-card deck as a list of (rank, suit) tuples."""
    deck = [(rank, suit) for suit in SUITS for rank in RANKS]
    random.shuffle(deck)
    return deck


def card_value(card):
    """Return the point value of a card tuple (rank, suit)."""
    return CARD_VALUES[card[0]]


def card_text(card):
    """Return a short display string such as 'K\u2660'."""
    return f"{card[0]}{card[1]}"


def hand_score(hand, revealed):
    """Score a 6-card hand, counting only cards that are face up.

    Args:
        hand: list of 6 card tuples.
        revealed: list of 6 booleans (True if face up).

    Returns:
        int: total score. A column with two face-up cards of equal rank is 0.
    """
    total = 0
    for top, bottom in COLUMNS:
        if revealed[top] and revealed[bottom] and hand[top][0] == hand[bottom][0]:
            continue  # matching column scores zero
        for i in (top, bottom):
            if revealed[i]:
                total += card_value(hand[i])
    return total


def load_scores():
    """Read saved scores from SCORE_FILE.

    Returns:
        list of (name, score) tuples. Missing or bad lines are skipped.
    """
    scores = []
    try:
        with open(SCORE_FILE, "r", encoding="utf-8") as file:
            for line in file:
                try:
                    name, score = line.strip().rsplit(",", 1)
                    scores.append((name, int(score)))
                except ValueError:
                    continue  # skip a corrupted line
    except FileNotFoundError:
        pass  # no scores yet
    return scores


def save_score(name, score):
    """Append one finished game's score to SCORE_FILE."""
    try:
        with open(SCORE_FILE, "a", encoding="utf-8") as file:
            file.write(f"{name},{score}\n")
    except OSError:
        messagebox.showwarning("Warning", "Could not save your score.")


def top_scores(count=5):
    """Return the best (lowest) `count` scores as a list of (name, score)."""
    return sorted(load_scores(), key=lambda entry: entry[1])[:count]


# ---------------------------------------------------------------------------
# GUI application
# ---------------------------------------------------------------------------
class GolfApp:
    """Main window: menu screen plus the playable game screen."""

    BG = "#1e5c3a"        # table green
    FACE_DOWN = "#2e5e8c"

    def __init__(self, root):
        """Set up the window and show the main menu."""
        self.root = root
        self.root.title("Golf Card Game")
        self.root.configure(bg=self.BG)
        self.root.geometry("640x700")
        self.frame = None
        self.active = False
        self.show_menu()

    # ----- screen helpers -------------------------------------------------
    def new_screen(self):
        """Destroy the current screen and return a fresh frame."""
        if self.frame is not None:
            self.frame.destroy()
        self.frame = tk.Frame(self.root, bg=self.BG)
        self.frame.pack(fill="both", expand=True, padx=10, pady=10)
        return self.frame

    def show_menu(self):
        """Display the main menu."""
        self.active = False
        frame = self.new_screen()
        tk.Label(frame, text="\u2660 GOLF \u2665", font=("Helvetica", 44, "bold"),
                 bg=self.BG, fg="white").pack(pady=(60, 5))
        tk.Label(frame, text="The 6-card golf game", font=("Helvetica", 16),
                 bg=self.BG, fg="#cfe8d8").pack(pady=(0, 30))
        options = [
            ("Play: 3 Holes (quick)", lambda: self.start_game(3)),
            ("Play: 9 Holes (full)", lambda: self.start_game(9)),
            ("How to Play (Rules)", self.show_rules),
            ("High Scores", self.show_high_scores),
            ("Quit", self.root.destroy),
        ]
        for text, command in options:
            tk.Button(frame, text=text, width=26, font=("Helvetica", 14),
                      command=command).pack(pady=6)

    def show_rules(self):
        """Open a scrollable window containing the rules."""
        window = tk.Toplevel(self.root)
        window.title("Rules")
        text = tk.Text(window, width=62, height=30, font=("Courier", 11), wrap="word")
        text.insert("1.0", RULES_TEXT)
        text.config(state="disabled")
        text.pack(padx=10, pady=10)
        tk.Button(window, text="Close", command=window.destroy).pack(pady=(0, 10))

    def show_high_scores(self):
        """Show the five best saved scores."""
        scores = top_scores()
        if not scores:
            messagebox.showinfo("High Scores", "No scores saved yet. Play a game!")
            return
        lines = [f"{rank}. {name}: {score}" for rank, (name, score) in enumerate(scores, 1)]
        messagebox.showinfo("High Scores (lowest wins)", "\n".join(lines))

    # ----- starting a game ------------------------------------------------
    def start_game(self, holes):
        """Ask for a name, then begin a game with the given number of holes."""
        name = simpledialog.askstring("Player name", "Enter your name:", parent=self.root)
        if name is None:
            return  # cancelled
        name = name.replace(",", "").strip() or "Player"
        self.player_name = name[:15]
        self.holes = holes
        self.hole = 1
        self.totals = {p: 0 for p in PLAYERS}
        self.active = True
        self.build_game_ui()
        self.start_hole()

    def start_hole(self):
        """Deal a new hole and begin the setup phase."""
        self.deck = build_deck()
        self.hands = {p: [self.deck.pop() for _ in range(6)] for p in PLAYERS}
        self.revealed = {p: [False] * 6 for p in PLAYERS}
        self.discard = [self.deck.pop()]
        self.held = None
        self.held_source = None
        self.ender = None
        self.setup_flips = 0
        self.phase = "setup"
        self.current = "You"
        # The computer flips two random cards right away
        for i in random.sample(range(6), 2):
            self.revealed["Computer"][i] = True
        self.status("Flip any 2 of your cards to start the hole.")
        self.render()

    # ----- building the screen -------------------------------------------
    def build_game_ui(self):
        """Create all widgets for the game screen (filled in by render)."""
        frame = self.new_screen()
        self.info_label = tk.Label(frame, font=("Helvetica", 14, "bold"), bg=self.BG, fg="white")
        self.info_label.pack()
        self.score_label = tk.Label(frame, font=("Helvetica", 12), bg=self.BG, fg="#cfe8d8")
        self.score_label.pack(pady=(0, 8))

        self.grids = {}
        self.cards = {}
        for player in ("Computer", "You"):
            if player == "You":
                self.build_middle(frame)
            box = tk.LabelFrame(frame, text=player, bg=self.BG, fg="white",
                                font=("Helvetica", 12, "bold"))
            box.pack(pady=6)
            self.grids[player] = box
            self.cards[player] = []
            for i in range(6):
                label = tk.Label(box, width=5, height=2, font=("Helvetica", 20, "bold"),
                                 relief="raised", bd=4)
                label.grid(row=i // 3, column=i % 3, padx=5, pady=5)
                if player == "You":
                    label.config(cursor="hand2")
                    label.bind("<Button-1>", lambda event, idx=i: self.on_card_click(idx))
                self.cards[player].append(label)
            label = tk.Label(box, font=("Helvetica", 11), bg=self.BG, fg="white")
            label.grid(row=2, column=0, columnspan=3)
            self.grids[player + "_score"] = label

        self.status_label = tk.Label(frame, font=("Helvetica", 13), bg=self.BG, fg="#ffe9a6",
                                     wraplength=580)
        self.status_label.pack(pady=8)

        bottom = tk.Frame(frame, bg=self.BG)
        bottom.pack()
        tk.Button(bottom, text="Rules", command=self.show_rules).pack(side="left", padx=6)
        tk.Button(bottom, text="Quit to Menu", command=self.quit_early).pack(side="left", padx=6)

    def build_middle(self, frame):
        """Create the deck, discard pile, and held-card area."""
        middle = tk.Frame(frame, bg=self.BG)
        middle.pack(pady=8)
        self.deck_label = tk.Label(middle, width=7, height=3, font=("Helvetica", 14, "bold"),
                                   relief="raised", bd=4, bg=self.FACE_DOWN, fg="white",
                                   cursor="hand2")
        self.deck_label.grid(row=0, column=0, padx=10)
        self.deck_label.bind("<Button-1>", lambda event: self.on_deck_click())
        self.discard_label = tk.Label(middle, width=5, height=2, font=("Helvetica", 20, "bold"),
                                      relief="raised", bd=4, bg="white", cursor="hand2")
        self.discard_label.grid(row=0, column=1, padx=10)
        self.discard_label.bind("<Button-1>", lambda event: self.on_discard_click())
        self.held_label = tk.Label(middle, text="", width=14, font=("Helvetica", 13),
                                   bg=self.BG, fg="white")
        self.held_label.grid(row=0, column=2, padx=10)
        self.discard_btn = tk.Button(middle, text="Discard Held Card",
                                     command=self.on_discard_held, state="disabled")
        self.discard_btn.grid(row=0, column=3, padx=10)

    # ----- drawing the current state -------------------------------------
    def status(self, text):
        """Update the status message (safe to call before widgets exist)."""
        if hasattr(self, "status_label"):
            self.status_label.config(text=text)

    def style_card(self, label, card, face_up):
        """Set one card label to look face up or face down."""
        if face_up:
            color = "#c0392b" if card[1] in ("\u2665", "\u2666") else "black"
            label.config(text=card_text(card), bg="white", fg=color)
        else:
            label.config(text="?", bg=self.FACE_DOWN, fg="white")

    def render(self):
        """Refresh every widget to match the game state."""
        self.info_label.config(text=f"Hole {self.hole} of {self.holes}   |   Turn: {self.current}")
        self.score_label.config(
            text=f"Totals  -  {self.player_name} (You): {self.totals['You']}   "
                 f"Computer: {self.totals['Computer']}")
        for player in PLAYERS:
            for i in range(6):
                self.style_card(self.cards[player][i], self.hands[player][i],
                                self.revealed[player][i])
            shown = hand_score(self.hands[player], self.revealed[player])
            self.grids[player + "_score"].config(text=f"Showing: {shown} pts")
        if self.discard:
            self.style_card(self.discard_label, self.discard[-1], True)
        else:
            self.discard_label.config(text="", bg="#dddddd")
        self.deck_label.config(text=f"DECK\n{len(self.deck)}")
        if self.held:
            self.held_label.config(text=f"Holding: {card_text(self.held)}")
        else:
            self.held_label.config(text="")
        can_discard = self.phase == "place" and self.held_source == "deck"
        self.discard_btn.config(state="normal" if can_discard else "disabled")

    # ----- human actions ---------------------------------------------------
    def draw_from_deck(self):
        """Draw the top deck card, reshuffling the discard pile if needed."""
        if not self.deck and len(self.discard) > 1:
            top = self.discard.pop()
            self.deck = self.discard
            random.shuffle(self.deck)
            self.discard = [top]
        return self.deck.pop() if self.deck else None

    def on_deck_click(self):
        """Human draws from the deck."""
        if self.current != "You" or self.phase != "draw":
            return
        card = self.draw_from_deck()
        if card is None:
            return
        self.held, self.held_source, self.phase = card, "deck", "place"
        self.status("Click one of your cards to swap, or discard the held card.")
        self.render()

    def on_discard_click(self):
        """Human takes the top discard card."""
        if self.current != "You" or self.phase != "draw" or not self.discard:
            return
        self.held, self.held_source, self.phase = self.discard.pop(), "discard", "place"
        self.status("Click one of your cards to swap with the card you took.")
        self.render()

    def on_discard_held(self):
        """Human discards the card drawn from the deck, then must flip a card."""
        if self.phase != "place" or self.held_source != "deck":
            return
        self.discard.append(self.held)
        self.held = None
        if all(self.revealed["You"]):
            self.end_turn()
        else:
            self.phase = "flip"
            self.status("Now flip one of your face-down cards.")
            self.render()

    def on_card_click(self, idx):
        """Handle a click on one of the human's six cards."""
        if self.current != "You":
            return
        hand, shown = self.hands["You"], self.revealed["You"]
        if self.phase == "setup":
            if not shown[idx]:
                shown[idx] = True
                self.setup_flips += 1
                if self.setup_flips == 2:
                    self.phase = "draw"
                    self.status("Your turn: click the DECK or the DISCARD pile.")
                self.render()
        elif self.phase == "place":
            old = hand[idx]
            hand[idx], shown[idx] = self.held, True
            self.discard.append(old)
            self.held = None
            self.end_turn()
        elif self.phase == "flip":
            if not shown[idx]:
                shown[idx] = True
                self.end_turn()

    # ----- turn flow --------------------------------------------------------
    def end_turn(self):
        """Finish the current turn: check for hole end, then pass the turn."""
        player = self.current
        if self.ender is None and all(self.revealed[player]):
            self.ender = player  # the other player gets one last turn
        elif self.ender is not None and player != self.ender:
            self.render()
            self.finish_hole()
            return
        self.current = "Computer" if player == "You" else "You"
        if self.current == "Computer":
            self.phase = "cpu"
            self.status("Computer is thinking...")
            self.render()
            self.root.after(900, self.cpu_turn)
        else:
            self.phase = "draw"
            self.status("Your turn: click the DECK or the DISCARD pile.")
            self.render()

    # ----- computer player -------------------------------------------------
    def cpu_pick_slot(self, card):
        """Choose which of the computer's slots to swap `card` into.

        Returns an index, or None if the best choice is not to swap.
        """
        hand, shown = self.hands["Computer"], self.revealed["Computer"]
        # 1) Make a matching column if possible
        for a, b in COLUMNS:
            for keep, other in ((a, b), (b, a)):
                if shown[keep] and hand[keep][0] == card[0] and \
                        not (shown[other] and hand[other][0] == card[0]):
                    return other
        # 2) Replace a clearly worse face-up card (not in a matched column)
        worst, worst_value = None, card_value(card) + 2
        for a, b in COLUMNS:
            matched = shown[a] and shown[b] and hand[a][0] == hand[b][0]
            for i in (a, b):
                if shown[i] and not matched and card_value(hand[i]) > worst_value:
                    worst, worst_value = i, card_value(hand[i])
        if worst is not None:
            return worst
        # 3) A low card is worth putting into a hidden slot
        hidden = [i for i in range(6) if not shown[i]]
        if hidden and card_value(card) <= 3:
            return random.choice(hidden)
        return None

    def cpu_turn(self):
        """Play one full turn for the computer."""
        if not self.active:
            return
        hand, shown = self.hands["Computer"], self.revealed["Computer"]
        from_discard = False
        if self.discard and self.cpu_pick_slot(self.discard[-1]) is not None:
            card, from_discard = self.discard.pop(), True
        else:
            card = self.draw_from_deck()
        slot = self.cpu_pick_slot(card)
        if slot is None and from_discard:
            hidden = [i for i in range(6) if not shown[i]]
            slot = random.choice(hidden) if hidden else \
                max(range(6), key=lambda i: card_value(hand[i]))
        if slot is None:
            self.discard.append(card)
            hidden = [i for i in range(6) if not shown[i]]
            if hidden:
                shown[random.choice(hidden)] = True
            self.status("Computer drew a card and discarded it, then flipped a card.")
        else:
            self.discard.append(hand[slot])
            hand[slot], shown[slot] = card, True
            self.status(f"Computer swapped in {card_text(card)}.")
        self.end_turn()

    # ----- end of hole / game ------------------------------------------------
    def finish_hole(self):
        """Reveal everything, add up the hole's scores, and continue."""
        hole_scores = {}
        for player in PLAYERS:
            self.revealed[player] = [True] * 6
            hole_scores[player] = hand_score(self.hands[player], self.revealed[player])
            self.totals[player] += hole_scores[player]
        self.phase = "done"
        self.render()
        messagebox.showinfo(
            f"Hole {self.hole} complete",
            f"{self.player_name} (You): {hole_scores['You']}\n"
            f"Computer: {hole_scores['Computer']}")
        if self.hole < self.holes:
            self.hole += 1
            self.start_hole()
        else:
            self.end_game()

    def end_game(self):
        """Announce the winner, save the score, and return to the menu."""
        mine, theirs = self.totals["You"], self.totals["Computer"]
        if mine < theirs:
            result = "You win!"
        elif mine > theirs:
            result = "The computer wins."
        else:
            result = "It's a tie!"
        save_score(self.player_name, mine)
        messagebox.showinfo(
            "Game over",
            f"{result}\n\n{self.player_name}: {mine}\nComputer: {theirs}")
        self.show_menu()

    def quit_early(self):
        """Confirm, then abandon the game and return to the menu."""
        if messagebox.askyesno("Quit", "Quit this game and return to the menu?"):
            self.show_menu()


def main():
    """Create the window and start the program."""
    root = tk.Tk()
    GolfApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
