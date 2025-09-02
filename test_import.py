import json

with open("private_location_mapping.json", "r") as f:
    data = json.load(f)

print(data)
