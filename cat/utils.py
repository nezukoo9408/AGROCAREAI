import os
import json
import torch
import torch.nn as nn
from torchvision import datasets, transforms, models

def get_data_loaders(data_dir, batch_size=32, validation_split=0.2):
    # Definition of data transformations
    data_transforms = {
        'train': transforms.Compose([
            transforms.RandomResizedCrop(224),
            transforms.RandomHorizontalFlip(),
            transforms.RandomRotation(20),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
        ]),
        'val': transforms.Compose([
            transforms.Resize(256),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
        ]),
    }

    # Load the dataset
    # Note: Using a custom Dataset wrapper or deepcopy is better for train/val transforms, 
    # but for simplicity we rely on RandomSplit and apply transform post-split.
    # To truly separate transforms per split natively:
    full_dataset = datasets.ImageFolder(data_dir)
    
    class_names = full_dataset.classes

    val_size = int(len(full_dataset) * validation_split)
    train_size = len(full_dataset) - val_size
    train_subset, val_subset = torch.utils.data.random_split(full_dataset, [train_size, val_size])

    # Workaround to apply different transforms
    class MapDataset(torch.utils.data.Dataset):
        def __init__(self, subset, transform=None):
            self.subset = subset
            self.transform = transform
            
        def __getitem__(self, index):
            x, y = self.subset[index]
            if self.transform:
                x = self.transform(x)
            return x, y
            
        def __len__(self):
            return len(self.subset)

    train_dataset = MapDataset(train_subset, transform=data_transforms['train'])
    val_dataset = MapDataset(val_subset, transform=data_transforms['val'])

    train_loader = torch.utils.data.DataLoader(train_dataset, batch_size=batch_size, shuffle=True, num_workers=0)
    val_loader = torch.utils.data.DataLoader(val_dataset, batch_size=batch_size, shuffle=False, num_workers=0)

    class_to_idx = full_dataset.class_to_idx
    return train_loader, val_loader, class_names, class_to_idx

def get_base_model(num_classes):
    model = models.resnet18(weights=models.ResNet18_Weights.DEFAULT)
    num_ftrs = model.fc.in_features
    model.fc = nn.Linear(num_ftrs, num_classes)
    return model

def load_or_create_model(model_path, class_map_path, current_class_names):
    """
    Loads an existing model for incremental learning or creates a new one.
    """
    if os.path.exists(model_path) and os.path.exists(class_map_path):
        print("Existing model/class map found.")
        with open(class_map_path, 'r') as f:
            old_class_to_idx = json.load(f)
            
        old_classes = sorted(old_class_to_idx.keys(), key=lambda k: old_class_to_idx[k])
        old_num_classes = len(old_classes)
        
        # Load the old model architecture
        model = get_base_model(old_num_classes)
        
        # Determine if we have new classes
        new_classes = [c for c in current_class_names if c not in old_class_to_idx]
        
        if new_classes:
            print(f"Found {len(new_classes)} new classes: {new_classes}")
            print("Performing incremental learning setup...")
            # Load old weights BEFORE modifying architecture
            model.load_state_dict(torch.load(model_path, map_location=torch.device('cpu')))
            
            # Expand classifier
            num_ftrs = model.fc.in_features
            new_num_classes = old_num_classes + len(new_classes)
            
            # Create a new linear layer
            new_fc = nn.Linear(num_ftrs, new_num_classes)
            
            # Copy over old weights and biases
            with torch.no_grad():
                new_fc.weight[:old_num_classes] = model.fc.weight
                new_fc.bias[:old_num_classes] = model.fc.bias
            
            model.fc = new_fc
            print(f"Model classifier expanded from {old_num_classes} to {new_num_classes} classes.")
        else:
            print("No new classes found. Loading model for continued training on existing classes.")
            model.load_state_dict(torch.load(model_path, map_location=torch.device('cpu')))
            
        # Update class_to_idx mapping
        updated_classes = old_classes + new_classes
        current_class_to_idx = {c: i for i, c in enumerate(updated_classes)}
        
        return model, current_class_to_idx, updated_classes

    else:
        print("No existing model/class map found. Creating a new base model...")
        current_class_to_idx = {c: i for i, c in enumerate(current_class_names)}
        model = get_base_model(len(current_class_names))
        return model, current_class_to_idx, current_class_names
