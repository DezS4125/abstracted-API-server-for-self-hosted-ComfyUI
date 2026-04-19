import requests
import json
import time
from loadJSON import load_json
import os
import mimetypes
import copy

# ComfyUI API endpoint
API_URL = "http://192.168.110.10:8188"
WORKFLOW = load_json('lastFrame.json')
DEFAULT_NEGATIVE_PROMPT = """low quality, worst quality, blurry, noisy, jpeg artifacts, compression artifacts,
                            bad anatomy, deformed, disfigured, malformed limbs, extra limbs, extra fingers, missing fingers,
                            mutated hands, poorly drawn hands, poorly drawn face, distorted face, asymmetrical face,
                            duplicate, cloned face, multiple heads, multiple bodies,
                            inconsistent style, style change, different art style, realism shift, cartoon shift,
                            inconsistent lighting, changing shadows, overexposed, underexposed,
                            inconsistent perspective, warped background, distorted proportions,
                            flicker, frame mismatch, temporal inconsistency, motion artifacts,
                            sudden color change, color banding, chromatic aberration,
                            text, watermark, logo, signature, subtitles, UI elements,
                            cropped, out of frame, cut off limbs, bad framing,
                            background clutter, messy composition
                            different person, different character, identity change, face change, hairstyle change,
                            eye color change, age change, gender change, inconsistent character"""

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

def upload_input_image(image_path, overwrite=False, image_type="input", subfolder=""):
    """
    Upload an image to ComfyUI and return the uploaded file metadata.

    Returns a dict like:
    {
        "name": "pikachu.png",
        "subfolder": "",
        "type": "input"
    }
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")

    mime_type = mimetypes.guess_type(image_path)[0] or "application/octet-stream"
    filename = os.path.basename(image_path)

    with open(image_path, "rb") as f:
        files = {
            "image": (filename, f, mime_type)
        }
        data = {
            "type": image_type,
            "overwrite": "true" if overwrite else "false",
        }
        if subfolder:
            data["subfolder"] = subfolder

        response = requests.post(f"{API_URL}/upload/image", files=files, data=data)
        response.raise_for_status()
        return response.json()

def generate_last_frame(
    firstFrame="images/pikachu.png",
    prompt="the existing character running to the right, in the same art style as the first frame, with motion blur and dynamic lighting to enhance the sense of movement. The background should show a blurred forest scene to emphasize speed, with vibrant colors and a cheerful atmosphere. Highly detailed, smooth shading, soft textures, and a polished anime style, ultra high quality, professional composition.",
    negative_prompt=DEFAULT_NEGATIVE_PROMPT,
):
    # Work on a copy so the global WORKFLOW is not mutated across calls
    workflow = copy.deepcopy(WORKFLOW)

    try:
        print(f"Uploading input image: {firstFrame}")
        upload_info = upload_input_image(firstFrame)

        uploaded_name = upload_info["name"]
        uploaded_subfolder = upload_info.get("subfolder", "")
        uploaded_type = upload_info.get("type", "input")

        print("Uploaded image info:")
        print(json.dumps(upload_info, indent=2))

        # Update workflow inputs
        # workflow["1"]["inputs"]["image"] = uploaded_name
        # workflow["4"]["inputs"]["text"] = prompt
        # workflow["5"]["inputs"]["text"] = negative_prompt

        # Optional: if your workflow/node setup needs subfolder or type somewhere else,
        # you would wire that in here. Standard LoadImage usually just uses the filename.

        print("Queueing prompt...")
        prompt_id = queue_prompt(workflow)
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
            "input_image": {
                "local_path": firstFrame,
                "uploaded_name": uploaded_name,
                "subfolder": uploaded_subfolder,
                "type": uploaded_type,
            },
            "images": downloaded,
        }

    except FileNotFoundError as e:
        print(f"Error: {e}")
    except requests.exceptions.ConnectionError:
        print(f"Error: Could not connect to ComfyUI at {API_URL}")
    except requests.exceptions.RequestException as e:
        print(f"HTTP error: {e}")
        if hasattr(e, "response") and e.response is not None:
            try:
                print("Response body:", e.response.text)
            except Exception:
                pass
    except TimeoutError as e:
        print(f"Timeout: {e}")
    except Exception as e:
        print(f"Unexpected error: {e}")

if __name__ == "__main__":
    generate_last_frame()
