import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, Dataset
import torchvision.transforms as transforms
from sklearn.metrics import classification_report, accuracy_score
import numpy as np
import pandas as pd
from PIL import Image
import os
import logging
from typing import Tuple, List
import matplotlib.pyplot as plt
from emotion_model import EmotionCNN
import cv2

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EmotionDataset(Dataset):
    """Custom dataset for emotion recognition training"""

    def __init__(self, data_dir: str, csv_file: str, transform=None, target_size=(224, 224)):
        self.data_dir = data_dir
        self.transform = transform
        self.target_size = target_size

        # Load annotations
        self.annotations = pd.read_csv(csv_file)

        # Emotion mapping
        self.emotion_to_idx = {
            'neutral': 0, 'happy': 1, 'sad': 2, 'angry': 3,
            'surprise': 4, 'disgust': 5, 'fear': 6, 'contempt': 7
        }

        self.idx_to_emotion = {v: k for k, v in self.emotion_to_idx.items()}

        # Filter valid samples
        self.valid_samples = []
        for _, row in self.annotations.iterrows():
            img_path = os.path.join(data_dir, row['image_path'])
            if os.path.exists(img_path) and row['emotion'] in self.emotion_to_idx:
                self.valid_samples.append({
                    'image_path': img_path,
                    'emotion': self.emotion_to_idx[row['emotion']],
                    'engagement': row.get('engagement', 0.5),
                    'confusion': row.get('confusion', 0.1)
                })

        logger.info(f"Loaded {len(self.valid_samples)} valid samples")

    def __len__(self):
        return len(self.valid_samples)

    def __getitem__(self, idx):
        sample = self.valid_samples[idx]

        # Load image
        try:
            image = cv2.imread(sample['image_path'])
            image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            image = cv2.resize(image, self.target_size)
            image = Image.fromarray(image)
        except Exception as e:
            logger.error(f"Error loading image {sample['image_path']}: {e}")
            # Return a black image as fallback
            image = Image.new('RGB', self.target_size, (0, 0, 0))

        # Apply transforms
        if self.transform:
            image = self.transform(image)

        # Prepare targets
        emotion_target = torch.tensor(sample['emotion'], dtype=torch.long)
        meta_target = torch.tensor([sample['engagement'], sample['confusion']], dtype=torch.float32)

        return image, emotion_target, meta_target


class EmotionTrainer:
    """Training class for emotion recognition model"""

    def __init__(self, model, device='cuda', learning_rate=0.001):
        self.model = model.to(device)
        self.device = device
        self.learning_rate = learning_rate

        # Loss functions
        self.emotion_criterion = nn.CrossEntropyLoss()
        self.meta_criterion = nn.MSELoss()

        # Optimizer
        self.optimizer = optim.Adam(model.parameters(), lr=learning_rate, weight_decay=1e-4)
        self.scheduler = optim.lr_scheduler.StepLR(self.optimizer, step_size=10, gamma=0.7)

        # Training history
        self.train_losses = []
        self.val_losses = []
        self.train_accuracies = []
        self.val_accuracies = []

    def train_epoch(self, train_loader):
        """Train for one epoch"""
        self.model.train()
        total_loss = 0
        correct_predictions = 0
        total_samples = 0

        for batch_idx, (images, emotion_targets, meta_targets) in enumerate(train_loader):
            images = images.to(self.device)
            emotion_targets = emotion_targets.to(self.device)
            meta_targets = meta_targets.to(self.device)

            # Forward pass
            self.optimizer.zero_grad()
            emotion_outputs, meta_outputs = self.model(images)

            # Calculate losses
            emotion_loss = self.emotion_criterion(emotion_outputs, emotion_targets)
            meta_loss = self.meta_criterion(meta_outputs, meta_targets)
            total_loss_batch = emotion_loss + 0.3 * meta_loss  # Weight meta loss less

            # Backward pass
            total_loss_batch.backward()
            torch.nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=1.0)
            self.optimizer.step()

            # Statistics
            total_loss += total_loss_batch.item()
            _, predicted = torch.max(emotion_outputs, 1)
            correct_predictions += (predicted == emotion_targets).sum().item()
            total_samples += emotion_targets.size(0)

            if batch_idx % 100 == 0:
                logger.info(f'Batch {batch_idx}/{len(train_loader)}, Loss: {total_loss_batch.item():.4f}')

        avg_loss = total_loss / len(train_loader)
        accuracy = correct_predictions / total_samples

        return avg_loss, accuracy

    def validate(self, val_loader):
        """Validate the model"""
        self.model.eval()
        total_loss = 0
        correct_predictions = 0
        total_samples = 0
        all_predictions = []
        all_targets = []

        with torch.no_grad():
            for images, emotion_targets, meta_targets in val_loader:
                images = images.to(self.device)
                emotion_targets = emotion_targets.to(self.device)
                meta_targets = meta_targets.to(self.device)

                # Forward pass
                emotion_outputs, meta_outputs = self.model(images)

                # Calculate losses
                emotion_loss = self.emotion_criterion(emotion_outputs, emotion_targets)
                meta_loss = self.meta_criterion(meta_outputs, meta_targets)
                total_loss += (emotion_loss + 0.3 * meta_loss).item()

                # Statistics
                _, predicted = torch.max(emotion_outputs, 1)
                correct_predictions += (predicted == emotion_targets).sum().item()
                total_samples += emotion_targets.size(0)

                all_predictions.extend(predicted.cpu().numpy())
                all_targets.extend(emotion_targets.cpu().numpy())

        avg_loss = total_loss / len(val_loader)
        accuracy = correct_predictions / total_samples

        return avg_loss, accuracy, all_predictions, all_targets

    def train(self, train_loader, val_loader, epochs=50, save_path='emotion_model.pth'):
        """Full training loop"""
        best_val_accuracy = 0

        logger.info(f"Starting training for {epochs} epochs...")

        for epoch in range(epochs):
            logger.info(f"\nEpoch {epoch + 1}/{epochs}")

            # Train
            train_loss, train_acc = self.train_epoch(train_loader)

            # Validate
            val_loss, val_acc, val_preds, val_targets = self.validate(val_loader)

            # Update scheduler
            self.scheduler.step()

            # Store history
            self.train_losses.append(train_loss)
            self.val_losses.append(val_loss)
            self.train_accuracies.append(train_acc)
            self.val_accuracies.append(val_acc)

            logger.info(f"Train Loss: {train_loss:.4f}, Train Acc: {train_acc:.4f}")
            logger.info(f"Val Loss: {val_loss:.4f}, Val Acc: {val_acc:.4f}")

            # Save best model
            if val_acc > best_val_accuracy:
                best_val_accuracy = val_acc
                self.save_model(save_path, epoch, val_acc)
                logger.info(f"New best model saved with accuracy: {val_acc:.4f}")

            # Print detailed metrics every 10 epochs
            if (epoch + 1) % 10 == 0:
                emotion_names = ['neutral', 'happy', 'sad', 'angry', 'surprise', 'disgust', 'fear', 'contempt']
                report = classification_report(val_targets, val_preds, target_names=emotion_names)
                logger.info(f"\nDetailed metrics at epoch {epoch + 1}:\n{report}")

        logger.info(f"\nTraining completed! Best validation accuracy: {best_val_accuracy:.4f}")
        return best_val_accuracy

    def save_model(self, path, epoch, accuracy):
        """Save model checkpoint"""
        torch.save({
            'epoch': epoch,
            'model_state_dict': self.model.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict(),
            'scheduler_state_dict': self.scheduler.state_dict(),
            'accuracy': accuracy,
            'train_losses': self.train_losses,
            'val_losses': self.val_losses,
            'train_accuracies': self.train_accuracies,
            'val_accuracies': self.val_accuracies
        }, path)

    def plot_training_history(self, save_path='training_history.png'):
        """Plot training history"""
        fig, ((ax1, ax2)) = plt.subplots(1, 2, figsize=(12, 4))

        # Loss plot
        ax1.plot(self.train_losses, label='Train Loss')
        ax1.plot(self.val_losses, label='Validation Loss')
        ax1.set_title('Training and Validation Loss')
        ax1.set_xlabel('Epoch')
        ax1.set_ylabel('Loss')
        ax1.legend()
        ax1.grid(True)

        # Accuracy plot
        ax2.plot(self.train_accuracies, label='Train Accuracy')
        ax2.plot(self.val_accuracies, label='Validation Accuracy')
        ax2.set_title('Training and Validation Accuracy')
        ax2.set_xlabel('Epoch')
        ax2.set_ylabel('Accuracy')
        ax2.legend()
        ax2.grid(True)

        plt.tight_layout()
        plt.savefig(save_path)
        plt.close()


def create_transforms():
    """Create data transforms for training and validation"""

    train_transform = transforms.Compose([
        transforms.Resize((256, 256)),
        transforms.RandomCrop((224, 224)),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2),
        transforms.RandomRotation(degrees=5),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])

    val_transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])

    return train_transform, val_transform


def main():
    """Main training function"""

    # Configuration
    config = {
        'data_dir': '/path/to/emotion/dataset',  # Update this path
        'train_csv': 'train_annotations.csv',
        'val_csv': 'val_annotations.csv',
        'batch_size': 32,
        'num_workers': 4,
        'epochs': 50,
        'learning_rate': 0.001,
        'device': 'cuda' if torch.cuda.is_available() else 'cpu'
    }

    logger.info(f"Training configuration: {config}")

    # Create transforms
    train_transform, val_transform = create_transforms()

    # Create datasets
    train_dataset = EmotionDataset(
        data_dir=config['data_dir'],
        csv_file=config['train_csv'],
        transform=train_transform
    )

    val_dataset = EmotionDataset(
        data_dir=config['data_dir'],
        csv_file=config['val_csv'],
        transform=val_transform
    )

    # Create data loaders
    train_loader = DataLoader(
        train_dataset,
        batch_size=config['batch_size'],
        shuffle=True,
        num_workers=config['num_workers'],
        pin_memory=True if config['device'] == 'cuda' else False
    )

    val_loader = DataLoader(
        val_dataset,
        batch_size=config['batch_size'],
        shuffle=False,
        num_workers=config['num_workers'],
        pin_memory=True if config['device'] == 'cuda' else False
    )

    logger.info(f"Train samples: {len(train_dataset)}, Val samples: {len(val_dataset)}")

    # Create model
    model = EmotionCNN(num_emotions=8, num_meta_states=2)

    # Create trainer
    trainer = EmotionTrainer(
        model=model,
        device=config['device'],
        learning_rate=config['learning_rate']
    )

    # Train the model
    best_accuracy = trainer.train(
        train_loader=train_loader,
        val_loader=val_loader,
        epochs=config['epochs'],
        save_path='pretrained/emotion_model_best.pth'
    )

    # Plot training history
    trainer.plot_training_history('training_history.png')

    logger.info(f"Training completed with best accuracy: {best_accuracy:.4f}")


if __name__ == "__main__":
    main()
