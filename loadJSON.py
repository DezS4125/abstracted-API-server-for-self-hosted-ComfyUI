import json

def load_json(file_path):
    """Load a JSON file and return the data."""
    with open(file_path, 'r') as f:
        data = json.load(f)
    return data

if __name__ == "__main__":
    data = load_json('firstFrame.json')
    print(json.dumps(data, indent=2))