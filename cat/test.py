import sys
import os
import json
import torch
from torchvision import transforms
from PIL import Image
from utils import get_base_model

def predict_single_image(image_path, model_path='model.pt', class_map_path='class_indices.json'):
    if not os.path.exists(model_path) or not os.path.exists(class_map_path):
        print(f"Error: Could not find {model_path} or {class_map_path}. Please train the model first.")
        return

    # Load class map
    with open(class_map_path, 'r') as f:
        class_to_idx = json.load(f)
        
    idx_to_class = {v: k for k, v in class_to_idx.items()}
    num_classes = len(class_to_idx)

    # Initialize and load model
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    model = get_base_model(num_classes)
    model.load_state_dict(torch.load(model_path, map_location=device))
    model = model.to(device)
    model.eval()

    # Transformations for prediction (same as validation)
    transform = transforms.Compose([
        transforms.Resize(256),
        transforms.CenterCrop(224),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    ])

    # Load and preprocess image
    try:
        image = Image.open(image_path).convert('RGB')
    except Exception as e:
        print(f"Error loading image: {e}")
        return

    input_tensor = transform(image)
    input_batch = input_tensor.unsqueeze(0).to(device)

    # Predict
    with torch.no_grad():
        output = model(input_batch)
        _, predicted_idx = torch.max(output, 1)
        predicted_idx = predicted_idx.item()

    predicted_class = idx_to_class[predicted_idx]
    
    print(f"\nImage: {image_path}")
    print(f"Predicted Disease: {predicted_class}")
    
    return predicted_class

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python test.py <path_to_image>")
        sys.exit(1)
        
    image_file = sys.argv[1]
    predict_single_image(image_file)
