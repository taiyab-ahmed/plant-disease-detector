# 🌿 Plant Disease Detector

A web app that identifies a plant disease from a leaf photo and suggests a treatment.

Upload a leaf photo → get the disease name, confidence score, and a treatment tip.

## Tech Stack
- **Dataset:** PlantVillage (New Plant Diseases Dataset, 38 classes, ~70k training images)
- **Model:** MobileNetV2 (transfer learning, pretrained on ImageNet)
- **Training:** Google Colab (T4 GPU), TensorFlow / Keras
- **App:** Streamlit

## How it works
1. The user uploads a leaf photo.
2. The image is resized to 224×224 and passed to the MobileNetV2-based classifier.
3. The model returns probabilities for 38 classes (healthy + diseased leaves of 14 crops).
4. The top prediction is shown with its confidence, plus a treatment tip from `treatments.py`.
5. If confidence is below 60%, the app warns the user that the model is unsure.

## Results
- Training: 3 epochs, frozen MobileNetV2 base + new classification head
- Validation accuracy: **~94.7%** (PlantVillage validation split)

### Manual tests on internet photos
| Photo | Prediction | Confidence | Correct? |
|---|---|---|---|
| Tomato early blight (field photo) | Tomato Early blight | 49.7% | ✅ |
| Tomato early blight (field photo) | Tomato Early blight | 57.9% | ✅ |
| Potato late blight | Potato Late blight | 73.1% | ✅ |
| Neem leaf (not in dataset) | Raspberry healthy | 42.7% | ❌ (unsupported crop) |
| Healthy tomato leaf (blurry, dark soil) | Tomato Early blight | 45.1% | ❌ |
| Healthy tomato leaf (white background) | Strawberry Leaf scorch | 61.7% | ❌ |

## Limitations (honest notes)
- **Domain gap:** PlantVillage photos are taken in a lab with plain backgrounds. On real field photos the model is often correct but less confident.
- **Healthy leaves:** In my tests, two healthy-leaf photos from the internet were wrongly flagged as diseased. The model may rely on background and photo style, not only the leaf.
- **Limited crops:** Only 14 crops / 38 classes are supported. Other plants (e.g. neem, mango, wheat) will get an unrelated prediction.
- **Small test set:** The manual tests above use only a handful of photos, so they are indicative, not a rigorous evaluation.
- Treatment tips are general guidance, not professional agricultural advice. Please consult a local agriculture expert (KVK) before spraying anything.

## Future improvements
- Fine-tune the top layers of MobileNetV2 with stronger augmentation (brightness, zoom, crop, blur)
- Add real-field datasets (e.g. PlantDoc) to reduce the domain gap
- Add an "unknown / not a supported plant" option
- Convert to TFLite and build a Flutter mobile app
- Add Hindi and regional language support

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```
Place `plant_model.keras` and `class_names.json` inside the `model/` folder
(created by running `notebooks/training.ipynb` on Google Colab).

## Project structure
```
plant-disease-detector/
├── app.py              # Streamlit app
├── treatments.py       # Disease -> treatment tips
├── requirements.txt
├── model/              # plant_model.keras, class_names.json
├── notebooks/          # training notebook
└── sample_images/
```