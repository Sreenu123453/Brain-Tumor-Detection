import cv2
import numpy as np
from tensorflow.keras.models import load_model
from PIL import Image
import matplotlib.pyplot as plt

# ✅ Change the model path as needed
model = load_model('BrainTumor10Epochs.h5')
# model = load_model('BrainTumor10EpochsCategorical.h5')  # Uncomment this to test the other model

# Load and preprocess the image
image_path = 'C:\\Users\\SLN\\Downloads\\archive\\pred\\pred0.jpg'
image = cv2.imread(image_path, cv2.IMREAD_COLOR)

if image is None:
    print("Error: Image not found at the path.")
    exit()

# Convert to RGB, resize, normalize
image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
img_pil = Image.fromarray(image_rgb)
img_resized = img_pil.resize((64, 64))
img_array = np.array(img_resized).astype('float32') / 255.0
input_img = np.expand_dims(img_array, axis=0)

# Predict
prediction = model.predict(input_img)

# Determine output type
if prediction.shape == (1, 1):  # Binary sigmoid model
    prob = prediction[0][0]
    result_label = "Yes, Tumor Detected" if prob >= 0.5 else "No Tumor Detected"
    confidence = prob if prob >= 0.5 else 1 - prob

elif prediction.shape == (1, 2):  # Categorical softmax model
    predicted_class = np.argmax(prediction)
    confidence = prediction[0][predicted_class]
    result_label = "Yes, Tumor Detected" if predicted_class == 1 else "No Tumor Detected"

else:
    print("Unsupported model output shape:", prediction.shape)
    exit()

# Output results
print(f"Predicted Class: {result_label}")
print(f"Confidence Score: {confidence:.4f}")
print(f"Raw Prediction Output: {prediction}")


