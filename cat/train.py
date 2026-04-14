import os
import copy
import json
import torch
import torch.nn as nn
import torch.optim as optim
from utils import get_data_loaders, load_or_create_model

def train_model(data_dir='mine', model_path='model.pt', class_map_path='class_indices.json', num_epochs=10, batch_size=32, learning_rate=0.001):
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")

    # 1. Load Data
    print("Loading data...")
    train_loader, val_loader, dataset_class_names, _ = get_data_loaders(data_dir, batch_size=batch_size)

    # 2. Setup Model (New or Incremental)
    model, class_to_idx, all_class_names = load_or_create_model(model_path, class_map_path, dataset_class_names)
    model = model.to(device)

    # 3. Save the new class mapping immediately
    with open(class_map_path, 'w') as f:
        json.dump(class_to_idx, f, indent=4)

    # 4. Loss and Optimizer
    criterion = nn.CrossEntropyLoss()
    
    # We might want to train the fc layer with a higher learning rate and the rest with lower,
    # but for simplicity, we optimize all parameters here.
    optimizer = optim.Adam(model.parameters(), lr=learning_rate)
    scheduler = optim.lr_scheduler.StepLR(optimizer, step_size=5, gamma=0.1)

    best_model_wts = copy.deepcopy(model.state_dict())
    best_acc = 0.0

    # 5. Training Loop
    print("Starting training...")
    for epoch in range(num_epochs):
        print(f'Epoch {epoch+1}/{num_epochs}')
        print('-' * 10)

        # Each epoch has a training and validation phase
        for phase, dataloader in [('train', train_loader), ('val', val_loader)]:
            if phase == 'train':
                model.train()  # Set model to training mode
            else:
                model.eval()   # Set model to evaluate mode

            running_loss = 0.0
            running_corrects = 0

            # Iterate over data.
            for batch_idx, (inputs, labels) in enumerate(dataloader):
                inputs = inputs.to(device)
                labels = labels.to(device)

                # Remap the labels from dataset class indices to our model's class indices
                # Because if we appended new classes, the dataset index might differ from our saved model index
                # This ensures backward/incremental compatibility.
                mapped_labels = []
                for label in labels:
                    original_class_name = dataset_class_names[label.item()]
                    mapped_labels.append(class_to_idx[original_class_name])
                
                mapped_labels = torch.tensor(mapped_labels).to(device)

                # zero the parameter gradients
                optimizer.zero_grad()

                # forward
                # track history if only in train
                with torch.set_grad_enabled(phase == 'train'):
                    outputs = model(inputs)
                    _, preds = torch.max(outputs, 1)
                    loss = criterion(outputs, mapped_labels)

                    # backward + optimize only if in training phase
                    if phase == 'train':
                        loss.backward()
                        optimizer.step()

                # statistics
                running_loss += loss.item() * inputs.size(0)
                running_corrects += torch.sum(preds == mapped_labels.data)

                # Print progress every 10 batches to avoid making it look stuck
                if (batch_idx + 1) % 10 == 0:
                    print(f"  {phase.capitalize()} Batch {batch_idx + 1}/{len(dataloader)} - Loss: {loss.item():.4f}")

            if phase == 'train':
                scheduler.step()

            if len(dataloader.dataset) > 0:
                epoch_loss = running_loss / len(dataloader.dataset)
                epoch_acc = running_corrects.double() / len(dataloader.dataset)
            else:
                epoch_loss = 0.0
                epoch_acc = torch.tensor(0.0).double()

            print(f'{phase} Loss: {epoch_loss:.4f} Acc: {epoch_acc:.4f}')

            # deep copy the model
            if phase == 'val' and epoch_acc >= best_acc:
                best_acc = epoch_acc
                best_model_wts = copy.deepcopy(model.state_dict())

        print()

    print(f'Best val Acc: {best_acc:4f}')

    # load best model weights
    model.load_state_dict(best_model_wts)
    
    print(f"Saving model to {model_path}...")
    torch.save(model.state_dict(), model_path)
    print("Training complete.")

if __name__ == '__main__':
    train_model()
