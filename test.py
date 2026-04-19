import requests


response = requests.post(
    "http://localhost:8000/generateFirstFrame",
    json={
        "prompt": "An adorable Pikachu standing in a lush green forest, big sparkling eyes and rosy cheeks glowing softly, with tiny sparks of electricity around its cheeks. The scene is bright and cheerful with warm sunlight filtering through the trees, soft shadows, and vibrant colors. Pikachu is the clear focal point, posed playfully with a happy expression. Highly detailed, smooth shading, soft textures, and a polished anime style, ultra high quality, professional composition.",
        "date": "today"}
)
print(response.status_code)
print(response.text)
