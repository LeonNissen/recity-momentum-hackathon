"""Classify one prepared high-resolution candidate crop with the saved seed-0 model."""

import argparse
import json
from pathlib import Path

from PIL import Image
import timm
from timm.data import create_transform
import torch


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('image', type=Path)
    parser.add_argument('--checkpoint', type=Path, default=Path(__file__).resolve().parent / 'results/seed0/model.pt')
    args = parser.parse_args()
    torch.set_num_threads(4)
    checkpoint = torch.load(args.checkpoint, map_location='cpu', weights_only=True)
    classes = checkpoint['classes']
    model = timm.create_model(checkpoint['model'], pretrained=False, num_classes=len(classes))
    model.load_state_dict(checkpoint['state_dict'])
    model.eval()
    transform = create_transform(**checkpoint['preprocessing'], is_training=False)
    with Image.open(args.image) as source:
        image = transform(source.convert('RGB')).unsqueeze(0)
    with torch.no_grad():
        scores = model(image).softmax(1)[0].tolist()
    print(json.dumps({'image': str(args.image), 'prediction': classes[max(range(len(scores)), key=scores.__getitem__)],
                      'scores': dict(zip(classes, scores)), 'seed': checkpoint['seed'],
                      'scope': 'High-resolution crop function; not a calibrated score or a city-map detection'}))


if __name__ == '__main__':
    main()
