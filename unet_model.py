import numpy as np
from keras.models import Model
from keras.layers import Input, Conv2D, MaxPooling2D, UpSampling2D, concatenate
from keras.preprocessing.image import img_to_array, load_img, array_to_img
from PIL import Image, ImageEnhance
import os

# --- U-Net Architecture ---
def build_unet(input_shape=(256, 256, 3)):
    inputs = Input(input_shape)
    # Encoder
    c1 = Conv2D(16, (3, 3), activation='relu', padding='same')(inputs)
    c1 = Conv2D(16, (3, 3), activation='relu', padding='same')(c1)
    p1 = MaxPooling2D((2, 2))(c1)

    c2 = Conv2D(32, (3, 3), activation='relu', padding='same')(p1)
    c2 = Conv2D(32, (3, 3), activation='relu', padding='same')(c2)
    p2 = MaxPooling2D((2, 2))(c2)

    c3 = Conv2D(64, (3, 3), activation='relu', padding='same')(p2)
    c3 = Conv2D(64, (3, 3), activation='relu', padding='same')(c3)
    p3 = MaxPooling2D((2, 2))(c3)

    # Bottleneck
    c4 = Conv2D(128, (3, 3), activation='relu', padding='same')(p3)
    c4 = Conv2D(128, (3, 3), activation='relu', padding='same')(c4)

    # Decoder
    u5 = UpSampling2D((2, 2))(c4)
    u5 = concatenate([u5, c3])
    c5 = Conv2D(64, (3, 3), activation='relu', padding='same')(u5)
    c5 = Conv2D(64, (3, 3), activation='relu', padding='same')(c5)

    u6 = UpSampling2D((2, 2))(c5)
    u6 = concatenate([u6, c2])
    c6 = Conv2D(32, (3, 3), activation='relu', padding='same')(u6)
    c6 = Conv2D(32, (3, 3), activation='relu', padding='same')(c6)

    u7 = UpSampling2D((2, 2))(c6)
    u7 = concatenate([u7, c1])
    c7 = Conv2D(16, (3, 3), activation='relu', padding='same')(u7)
    c7 = Conv2D(16, (3, 3), activation='relu', padding='same')(c7)

    outputs = Conv2D(1, (1, 1), activation='sigmoid')(c7)
    model = Model(inputs=[inputs], outputs=[outputs])
    return model

# Load U-Net model (weights placeholder)
def load_unet_model(weights_path=None):
    model = build_unet()
    if weights_path and os.path.exists(weights_path):
        model.load_weights(weights_path)
    return model

# Segment tumor in MRI image
def segment_tumor(image_path, model, output_mask_path, output_overlay_path):
    # Load and preprocess image
    img = load_img(image_path, target_size=(256, 256))
    img_arr = img_to_array(img) / 255.0
    input_img = np.expand_dims(img_arr, axis=0)
    # Predict mask
    pred_mask = model.predict(input_img)[0, :, :, 0]
    mask = (pred_mask > 0.5).astype(np.uint8) * 255
    # Save mask
    mask_img = Image.fromarray(mask).convert('L')
    mask_img.save(output_mask_path)
    # Overlay mask on original image
    orig_img = img.convert('RGBA')
    mask_rgba = Image.fromarray(np.stack([mask, np.zeros_like(mask), np.zeros_like(mask), mask//2], axis=-1), 'RGBA')
    overlay = Image.alpha_composite(orig_img, mask_rgba)
    overlay = overlay.convert('RGB')
    overlay.save(output_overlay_path)
    return output_mask_path, output_overlay_path 