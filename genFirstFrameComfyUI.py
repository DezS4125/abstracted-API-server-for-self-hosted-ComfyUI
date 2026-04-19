import requests
import json
import time
from loadJSON import load_json

# ComfyUI API endpoint
API_URL = "http://192.168.110.10:8188"
WORKFLOW = load_json('firstFrame.json')

def queue_prompt(prompt):
    """Queue a prompt to ComfyUI and return the prompt ID."""
    p = {"prompt": prompt}
    response = requests.post(f"{API_URL}/prompt", json=p)
    response.raise_for_status()
    return response.json()["prompt_id"]


def check_status(prompt_id):
    """Check the status of a queued prompt."""
    response = requests.get(f"{API_URL}/history/{prompt_id}")
    response.raise_for_status()
    return response.json()


def poll_until_completion(prompt_id, timeout=600, poll_interval=1):
    """Poll the API until the prompt is complete or timeout is reached."""
    start_time = time.time()
    while time.time() - start_time < timeout:
        history = check_status(prompt_id)
        if prompt_id in history:
            return history[prompt_id]
        time.sleep(poll_interval)
    raise TimeoutError(f"Prompt {prompt_id} did not complete within {timeout} seconds")

def download_image(image_info, save_path=None):
    params = {
        "filename": image_info["filename"],
        "subfolder": image_info.get("subfolder", ""),
        "type": image_info.get("type", "output"),
    }

    response = requests.get(f"{API_URL}/view", params=params)
    response.raise_for_status()

    if save_path is None:
        save_path = image_info["filename"]

    with open(save_path, "wb") as f:
        f.write(response.content)

    return save_path

def generate_first_frame(prompt="Draw a banana"):
    # Update the prompt in the workflow
    WORKFLOW["57:27"]["inputs"]["text"] = prompt

    try:
        print("Queueing prompt...")
        prompt_id = queue_prompt(WORKFLOW)
        print(f"Prompt ID: {prompt_id}")

        print("Waiting for completion...")
        result = poll_until_completion(prompt_id)
        print("Workflow completed successfully!")
        print(json.dumps(result, indent=2))

        outputs = result.get("outputs", {})
        downloaded = []
        for node_id, node_output in outputs.items():
            images = node_output.get("images", [])
            for i, image_info in enumerate(images):
                save_name = f"downloaded_{i}_{image_info['filename']}"
                path = download_image(image_info, f"images/{save_name}")
                print(f"Downloaded: {path}")
                downloaded.append({
                    "node_id": node_id,
                    "filename": image_info["filename"],
                    "saved_path": path,
                    "subfolder": image_info.get("subfolder", ""),
                    "type": image_info.get("type", "output"),
                })
        if not downloaded:
            raise ValueError("No images were generated")
        return {
            "prompt_id": prompt_id,
            "images": downloaded,
        }

    except requests.exceptions.ConnectionError:
        print(f"Error: Could not connect to ComfyUI at {API_URL}")
    except requests.exceptions.RequestException as e:
        print(f"Error: {e}")
    except TimeoutError as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    generate_first_frame()
