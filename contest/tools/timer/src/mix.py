"""Timing fixture only. The final response is always empty."""
ACTIONS = ("Y 001122234", "G 58296470 4", "L 0628149", "R 74817",
           "G 630947512 5", "L 895740632", "S -")

def decide(history):
    return ACTIONS[len(history)]
