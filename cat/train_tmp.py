import os
import shutil
from train import train_model

# Directories
src_dir = '.'
tmp_dir = 'tmp_mine'

# Specific classes and images we want to train on
images_to_train = [
    ("FUNGAL    Tomato Early blight", "teb.jpg"),
    ("BACTERIAL   Peach Bacterial spot", "pbs.jpg")
]

# Ensure tmp_dir is clean
if os.path.exists(tmp_dir):
    shutil.rmtree(tmp_dir)

os.makedirs(tmp_dir)

for class_name, img_name in images_to_train:
    class_dir = os.path.join(tmp_dir, class_name)
    os.makedirs(class_dir, exist_ok=True)
    
    src_path = os.path.join(src_dir, img_name)
    dst_path = os.path.join(class_dir, img_name)
    
    if os.path.exists(src_path):
        shutil.copy2(src_path, dst_path)
    else:
        print(f"Warning: Could not find {src_path}")

print(f"Starting training on just the 2 images in {tmp_dir}...")
# Train the model pointing to tmp_dir
train_model(data_dir=tmp_dir, num_epochs=10)

print("Cleaning up temporary directory...")
shutil.rmtree(tmp_dir)
print("Done.")
