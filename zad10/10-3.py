"""Jednoręki bandyta (slot machine) w tkinter.

Trzy bębny z symbolami (5 obrazków z katalogu icons/), przycisk losowania
i etykieta z wynikiem. Wygrana = trzy jednakowe symbole.
"""

import random
import tkinter as tk
from pathlib import Path

ICON_DIR = Path(__file__).resolve().parent / "icons"
SYMBOLS = ["cherry", "lemon", "bell", "star", "seven"]

SPIN_TICKS = (12, 18, 24)   # po ilu krokach animacji zatrzymuje się każdy bęben
TICK_MS = 70                # odstęp między klatkami animacji

BG = "#262640"
REEL_BG = "#f4f1e8"


class SlotMachine(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Jednoręki bandyta")
        self.configure(bg=BG, padx=20, pady=20)
        self.resizable(False, False)

        # Obrazki trzymamy w atrybucie, żeby GC ich nie usunął.
        self.images = {name: tk.PhotoImage(file=ICON_DIR / f"{name}.png")
                       for name in SYMBOLS}

        tk.Label(self, text="JEDNORĘKI BANDYTA", font=("Arial", 20, "bold"),
                 fg="#ffcc00", bg=BG).pack(pady=(0, 15))

        reels_frame = tk.Frame(self, bg=BG)
        reels_frame.pack()

        self.current = [random.choice(SYMBOLS) for _ in range(3)]
        self.reels = []
        for i in range(3):
            lbl = tk.Label(reels_frame, image=self.images[self.current[i]],
                           bg=REEL_BG, width=140, height=140,
                           relief="sunken", bd=4)
            lbl.grid(row=0, column=i, padx=6)
            self.reels.append(lbl)

        self.button = tk.Button(self, text="LOSUJ", font=("Arial", 16, "bold"),
                                bg="#d62828", fg="white",
                                activebackground="#ff4040",
                                activeforeground="white",
                                width=12, command=self.spin)
        self.button.pack(pady=15)

        self.result = tk.Label(self, text="Naciśnij LOSUJ, aby zagrać",
                               font=("Arial", 14), fg="white", bg=BG)
        self.result.pack()

        self.games = 0
        self.wins = 0
        self.stats = tk.Label(self, text="", font=("Arial", 10),
                              fg="#a0a0c0", bg=BG)
        self.stats.pack(pady=(8, 0))
        self.update_stats()

        self.bind("<space>", lambda e: self.spin())
        self.bind("<Return>", lambda e: self.spin())

    def spin(self):
        if self.button["state"] == "disabled":
            return
        self.button.config(state="disabled")
        self.result.config(text="Losowanie...", fg="white")
        # Wynik jest losowany od razu, animacja tylko go "odsłania".
        self.final = [random.choice(SYMBOLS) for _ in range(3)]
        self.animate(0)

    def animate(self, tick):
        for i, lbl in enumerate(self.reels):
            if tick < SPIN_TICKS[i]:
                self.current[i] = random.choice(SYMBOLS)
            else:
                self.current[i] = self.final[i]
            lbl.config(image=self.images[self.current[i]])

        if tick < max(SPIN_TICKS):
            self.after(TICK_MS, self.animate, tick + 1)
        else:
            self.finish()

    def finish(self):
        self.games += 1
        if self.final[0] == self.final[1] == self.final[2]:
            self.wins += 1
            self.result.config(text="WYGRANA! Trzy jednakowe symbole!",
                               fg="#3ddc84")
            self.flash(6)
        else:
            self.result.config(text="Przegrana, spróbuj jeszcze raz.",
                               fg="#ff6b6b")
        self.update_stats()
        self.button.config(state="normal")

    def flash(self, n):
        """Miganie bębnów po wygranej."""
        color = "#ffe066" if n % 2 == 1 else REEL_BG
        for lbl in self.reels:
            lbl.config(bg=color)
        if n > 0:
            self.after(150, self.flash, n - 1)

    def update_stats(self):
        self.stats.config(text=f"Gry: {self.games}   Wygrane: {self.wins}")


if __name__ == "__main__":
    SlotMachine().mainloop()
