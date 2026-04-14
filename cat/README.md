# Plant Disease Classification (Stage 2)

This directory contains the second-stage model for classifying specific plant diseases from pre-filtered "Diseased" images.

## Features
- **Transfer Learning**: Uses an efficient pre-trained ResNet18 backbone.
- **Data Augmentation**: Regularization to prevent overfitting on smaller classes.
- **Incremental Learning**: Automatically expands the classifier layer when new folders (classes) are added to `mine/`.
- **Standalone Inference**: Test single images using `test.py`.

## Directory Structure
- `mine/`: Contains the image datasets, structured by class folders (e.g., `mine/Apple___Apple_scab/`).
- `utils.py`: Datasets, transformations, and incremental model logic.
- `train.py`: The training pipeline.
- `test.py`: Standalone script to test an image against the trained model.
- `model.pt`: The model weights (generated after training).
- `class_indices.json`: The JSON mapping of class names to model indices (generated after training).

## How to Train

1. Place your diseased plant image datasets in the `mine/` folder. Ensure they are structured as `<class_name>/<image_files>`.
2. Run the training script:
   ```bash
   python train.py
   ```
   *Note: If you add new class folders later, simply run `python train.py` again. The model will automatically identify the new classes, expand its output size, preserve its knowledge of old classes, and train to accommodate the new ones.*

## How to Test

To test a single image and get the predicted disease name, use the testing script:
```bash
python test.py "path_to_some_image.jpg"
```
Make sure `model.pt` and `class_indices.json` exist before testing.

## Integration
To integrate this into your main pipeline, you can import and call `predict_single_image` from `test.py`, or copy the inference code snippet over.
