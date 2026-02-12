# build.py
import zipfile
import os

def build():
    addon_dir = "addon"
    output = "screenList-1.0.nvda-addon"

    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(addon_dir):
            for file in files:
                filepath = os.path.join(root, file)
                arcname = os.path.relpath(filepath, addon_dir)
                zf.write(filepath, arcname)

    print(f"Built: {output}")

if __name__ == "__main__":
    build()
