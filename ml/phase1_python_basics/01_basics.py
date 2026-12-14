"""
Phase 1 - Script 1: Python basics through a bird-identification lens.

Concepts: variables, data types, lists, dictionaries, loops, if/else,
functions, f-strings.

Run:  py ml/phase1_python_basics/01_basics.py
"""

# ---------------------------------------------------------------
# 1. Variables and data types
# ---------------------------------------------------------------
# A variable is a named box that holds a value. Python figures out
# the type automatically.
common_name = "House Sparrow"          # str   (text)
scientific_name = "Passer domesticus"  # str
num_classes = 525                      # int   (whole number)
confidence = 0.87                      # float (decimal number)
is_endangered = False                  # bool  (True / False)

print("=== 1. Variables ===")
print(common_name, type(common_name))
print(num_classes, type(num_classes))
print(confidence, type(confidence))
print(is_endangered, type(is_endangered))

# ---------------------------------------------------------------
# 2. Lists: an ordered collection, accessed by position (index)
# ---------------------------------------------------------------
# Our model will output a list of class names. Index 0 is the first item.
class_names = ["Common Myna", "House Sparrow", "Indian Peafowl"]

print("\n=== 2. Lists ===")
print("First class :", class_names[0])
print("Last class  :", class_names[-1])   # negative index counts from the end
print("How many    :", len(class_names))

# ---------------------------------------------------------------
# 3. Dictionaries: key -> value lookup (like a tiny database row)
# ---------------------------------------------------------------
# Later, the backend will turn database rows into dictionaries like this
# and send them to the website as JSON.
bird = {
    "common_name": "Indian Peafowl",
    "scientific_name": "Pavo cristatus",
    "family": "Phasianidae",
    "native_names": {"Hindi": "Mor"},
}

print("\n=== 3. Dictionaries ===")
print("Scientific name:", bird["scientific_name"])
print("Hindi name     :", bird["native_names"]["Hindi"])
# .get() returns a default instead of crashing when a key is missing
print("Diet           :", bird.get("diet", "not recorded yet"))

# ---------------------------------------------------------------
# 4. Loops and if/else
# ---------------------------------------------------------------
# A model gives one probability per class. These numbers are MADE UP
# for teaching; a real model will produce them in Phase 5.
probabilities = [0.05, 0.87, 0.08]

print("\n=== 4. Loops ===")
# zip() walks two lists side by side
for name, prob in zip(class_names, probabilities):
    print(f"{name:<15} {prob:.2f}")

# ---------------------------------------------------------------
# 5. Functions: reusable, named blocks of logic
# ---------------------------------------------------------------
def pick_top_prediction(names, probs, threshold=0.6):
    """Return (name, confidence) of the most likely class,
    or ("Unknown", confidence) if the model is not confident enough."""
    best_index = probs.index(max(probs))   # position of the largest value
    best_prob = probs[best_index]

    if best_prob >= threshold:
        return names[best_index], best_prob
    else:
        return "Unknown", best_prob


print("\n=== 5. Functions ===")
label, conf = pick_top_prediction(class_names, probabilities)
print(f"Prediction: {label} ({conf:.0%} confident)")

# Same function, but an unclear image where no class stands out
unclear = [0.40, 0.35, 0.25]
label, conf = pick_top_prediction(class_names, unclear)
print(f"Prediction: {label} ({conf:.0%} confident)")
