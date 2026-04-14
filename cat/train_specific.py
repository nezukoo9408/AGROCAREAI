import os
import json
import torch
import torch.nn as nn
import torch.optim as optim
from torchvision import transforms
from PIL import Image
from utils import load_or_create_model
from test import predict_single_image

class CustomFileListDataset(torch.utils.data.Dataset):
    def __init__(self, image_list, class_to_idx, transform=None):
        self.image_list = image_list
        self.class_to_idx = class_to_idx
        self.transform = transform

    def __len__(self):
        return len(self.image_list)

    def __getitem__(self, idx):
        img_path, class_name = self.image_list[idx]
        image = Image.open(img_path).convert('RGB')
        
        if self.transform:
            image = self.transform(image)
            
        label = self.class_to_idx[class_name]
        return image, label

def train_on_specific_images():
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")

    # The corrections requested
    images_to_train = [
        ("tylcv1.jpg", "VIRAL   Tomato Yellow Leaf Curl Virus"),
        ("tylcv2.jpg", "VIRAL   Tomato Yellow Leaf Curl Virus"),
        ("tmv1.jpg", "VIRAL   Tomato mosaic virus"),
        ("corn1.jpg", "FUNGAL  Corn (maize) Cercospora leaf spot Gray leaf spot")
    ]
    
    # Check if files exist
    for img_path, _ in images_to_train:
        if not os.path.exists(img_path):
            print(f"Error: image {img_path} not found.")
            return

    # Load model and class indices
    model_path = 'model.pt'
    class_map_path = 'class_indices.json'
    
    with open(class_map_path, 'r') as f:
        existing_class_to_idx = json.load(f)
    
    # the load_or_create_model expects dataset_class_names as a list of strings
    existing_class_names = list(existing_class_to_idx.keys())
    
    model, class_to_idx, all_class_names = load_or_create_model(model_path, class_map_path, existing_class_names)
    model = model.to(device)

    # Prepare dataset
    # Reusing the augmentation transforms to prevent pure memorization of the exact pixel values, 
    # but still enforcing the correction.
    train_transform = transforms.Compose([
        transforms.RandomResizedCrop(224),
        transforms.RandomHorizontalFlip(),
        transforms.RandomRotation(20),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    ])
    
    dataset = CustomFileListDataset(images_to_train, class_to_idx, transform=train_transform)
    # batch_size=4 because we have exactly 4 images
    dataloader = torch.utils.data.DataLoader(dataset, batch_size=4, shuffle=True)

    criterion = nn.CrossEntropyLoss()
    # using a slightly higher learning rate to quickly override previous wrong predictions
    optimizer = optim.Adam(model.parameters(), lr=0.001)

    num_epochs = 20
    model.train()
    
    print("\nStarting incremental training on specific images...")
    for epoch in range(num_epochs):
        running_loss = 0.0
        running_corrects = 0
        
        for inputs, labels in dataloader:
            inputs = inputs.to(device)
            labels = labels.to(device)

            optimizer.zero_grad()
            
            with torch.set_grad_enabled(True):
                outputs = model(inputs)
                _, preds = torch.max(outputs, 1)
                loss = criterion(outputs, labels)
                
                loss.backward()
                optimizer.step()
                
            running_loss += loss.item() * inputs.size(0)
            running_corrects += torch.sum(preds == labels.data)
            
        epoch_loss = running_loss / len(dataset)
        epoch_acc = running_corrects.double() / len(dataset)
        
        if (epoch + 1) % 5 == 0 or epoch == 0:
            print(f'Epoch {epoch+1}/{num_epochs} - Loss: {epoch_loss:.4f} Acc: {epoch_acc:.4f}')

    # Save model
    print("\nSaving corrected model weights...")
    torch.save(model.state_dict(), model_path)
    
    # Test predictions
    print("\nTesting new predictions...")
    correct_count = 0
    for img_path, target_class in images_to_train:
        predicted = predict_single_image(img_path, model_path, class_map_path)
        if predicted == target_class:
            correct_count += 1
            print(f"  -> Prediction MATCHES target!")
        else:
            print(f"  -> Prediction INCORRECT. Expected: {target_class}")
            
    print(f"\nFinal Accuracy on training set: {correct_count}/{len(images_to_train)} ({(correct_count/len(images_to_train))*100:.2f}%)")

if __name__ == '__main__':
    train_on_specific_images()
