import os
from dotenv import load_dotenv
from supabase import create_client, Client

# Load variables from .env file
load_dotenv()

# Configuration
URL = os.getenv("SUPABASE_URL")
KEY = os.getenv("SUPABASE_SERVICE_KEY")
BUCKET_NAME = "user-images"

# Initialize Supabase client
supabase: Client = create_client(URL, KEY)

def upload_local_image(local_path, destination_path):
    try:
        # 1. Read the file from your computer
        with open(local_path, 'rb') as f:
            file_data = f.read()
        
        # 2. Upload to Supabase
        # destination_path is the name/folder inside the bucket
        response = supabase.storage.from_(BUCKET_NAME).upload(
            path=destination_path,
            file=file_data,
            file_options={"content-type": "image/jpeg", "upsert": "true"}
        )
        
        # 3. Get the public URL
        public_url = supabase.storage.from_(BUCKET_NAME).get_public_url(destination_path)
        
        print(f"✅ Success! Image uploaded.\nURL: {public_url}")
        return public_url

    except Exception as e:
        print(f"❌ Error: {e}")

# --- Usage ---
# Replace 'my_photo.jpg' with your actual local file name
upload_local_image("test2.jpg", "uploads/profile_pic.jpg")