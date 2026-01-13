import os
import uuid
from dotenv import load_dotenv
from supabase import create_client, Client
from google import genai
from google.genai import types


load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")



if not SUPABASE_URL.endswith("/"):
    SUPABASE_URL += "/"

BUCKET_NAME = "user-images"

supabase: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
gemini_client = genai.Client(api_key=GEMINI_API_KEY)

def upload_local_image(local_path: str, destination_path: str) -> bytes:
    with open(local_path, "rb") as f:
        file_data = f.read()

    supabase.storage.from_(BUCKET_NAME).upload(
        path=destination_path,
        file=file_data,
        file_options={
            "content-type": "image/jpeg",
            "upsert": "true"   
        }
    )

    print(f"📤 Uploaded → {destination_path}")
    return file_data


def delete_image(destination_path: str):
    supabase.storage.from_(BUCKET_NAME).remove([destination_path])
    print(f"Deleted → {destination_path}")

def is_image_nsfw(image_bytes: bytes) -> bool:
    result = gemini_client.models.generate_content(
        model="gemini-2.0-flash",
        contents=[
            types.Part.from_bytes(
                data=image_bytes,
                mime_type="image/jpeg"
            ),
            "Is this image safe for a general audience? Reply only SAFE or UNSAFE."
        ]
    )

    # Safety filter triggered
    if not result.candidates or result.candidates[0].finish_reason == types.FinishReason.SAFETY:
        print("Gemini safety filters triggered")
        return True

    decision = result.text.strip().upper()
    print("Gemini Decision:", decision)

    return "UNSAFE" in decision


def move_temp_to_final(temp_path: str) -> str:
    image_bytes = supabase.storage.from_(BUCKET_NAME).download(temp_path)

    final_path = f"final/{uuid.uuid4()}.jpg"

    supabase.storage.from_(BUCKET_NAME).upload(
        path=final_path,
        file=image_bytes,
        file_options={"content-type": "image/jpeg"}
    )

    delete_image(temp_path)

    public_url = supabase.storage.from_(BUCKET_NAME).get_public_url(final_path)
    return public_url


def moderate_and_store(local_image_path: str):
    temp_path = f"temp/{uuid.uuid4()}.jpg"

    # Step 1: Upload to TEMP
    image_bytes = upload_local_image(local_image_path, temp_path)

    # Step 2: NSFW check
    if is_image_nsfw(image_bytes):
        delete_image(temp_path)
        return {
            "success": False,
            "message": "Image rejected: NSFW / 18+ content detected"
        }

    # Step 3: Move to FINAL
    final_url = move_temp_to_final(temp_path)

    return {
        "success": True,
        "message": "Image uploaded successfully",
        "url": final_url
    }

if __name__ == "__main__":
    result = moderate_and_store("test1.jpg")
    print("\nRESULT:", result)
