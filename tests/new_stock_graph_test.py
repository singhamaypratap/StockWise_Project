import random

# 1. Generate a random integer between 1 and 10 (inclusive)
rand_int = random.randint(1, 10)

# 2. Generate a random float between 0.0 and 1.0
rand_float = random.random()

# 3. Pick a single random item from a list
colors = ["red", "blue", "green", "yellow"]
picked_color = random.choice(colors)

# 4. Pick multiple unique items from a list
two_colors = random.sample(colors, k=2)

# 5. Shuffle a list in place
random.shuffle(colors)

print(f"Integer: {rand_int}, Float: {rand_float:.2f}")
print(f"Picked: {picked_color}, Sample: {two_colors}")
print(f"Shuffled list: {colors}")
