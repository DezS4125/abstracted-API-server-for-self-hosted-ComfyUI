from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
import os
import shutil
from genFirstFrameComfyUI import generate_first_frame
from genLastFrameComfyUI import generate_last_frame

app = FastAPI()

API_URL = "http://192.168.110.10:8188"
IMAGE_FOLDER = "images"  # folder where your images are stored

# Define request body structure
class GenerateRequest(BaseModel):
    prompt: str
    date: str

@app.get("/")
def home():
    return {"message": "API is running"}

@app.get("/items/{item_id}")
def get_item(item_id: int):
    return {"item_id": item_id}


@app.post("/generateFirstFrame")
def generate_first_frame_endpoint(data: GenerateRequest):
    # print(data)
    # # Extract values
    prompt = data.prompt
    # # date = data.date

    # # Print them
    # print(f"Prompt: {prompt}")
    # print(f"Date: {date}")
    result = generate_first_frame(prompt)
    print(f"Result: {result}")
    return result


# @app.post("/generateLastFrame")
# def generate_last_frame_endpoint(file: UploadFile, date: str):
#     # Extract values
#     prompt = data.prompt
#     date = data.date

#     # Print them
#     print(f"Prompt: {prompt}")
#     print(f"Date: {date}")
#     result = generate_first_frame(prompt)
#     return result



# serve images from the folder images
@app.get("/images/{image_name}")
def get_image(image_name: str):
    file_path = os.path.join(IMAGE_FOLDER, image_name)

    # Security check: prevent path traversal
    if not os.path.abspath(file_path).startswith(os.path.abspath(IMAGE_FOLDER)):
        raise HTTPException(status_code=400, detail="Invalid file path")

    # Check if file exists
    if not os.path.isfile(file_path):
        raise HTTPException(status_code=404, detail="Image not found")

    return FileResponse(file_path)