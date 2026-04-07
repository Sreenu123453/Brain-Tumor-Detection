import numpy as np
import tensorflow as tf
from tensorflow.keras.preprocessing.image import img_to_array, load_img
from tensorflow.keras.models import Model
from tensorflow.keras import backend as K
from PIL import Image
import cv2

# Grad-CAM for Keras models
def generate_gradcam(model, img_path, output_path, last_conv_layer_name=None):
    # Load and preprocess image
    img = load_img(img_path, target_size=(64, 64))
    img_arr = img_to_array(img) / 255.0
    input_img = np.expand_dims(img_arr, axis=0)

    # If not specified, find last conv layer
    if last_conv_layer_name is None:
        for layer in reversed(model.layers):
            if 'conv' in layer.name:
                last_conv_layer_name = layer.name
                break
    last_conv_layer = model.get_layer(last_conv_layer_name)

    grad_model = Model([model.inputs], [last_conv_layer.output, model.output])
    with tf.GradientTape() as tape:
        conv_outputs, predictions = grad_model(input_img)
        loss = predictions[:, 0]  # For binary classification
    grads = tape.gradient(loss, conv_outputs)
    pooled_grads = K.mean(grads, axis=(0, 1, 2))
    conv_outputs = conv_outputs[0].numpy()
    pooled_grads = pooled_grads.numpy()
    for i in range(pooled_grads.shape[-1]):
        conv_outputs[:, :, i] *= pooled_grads[i]
    heatmap = np.mean(conv_outputs, axis=-1)
    heatmap = np.maximum(heatmap, 0)
    heatmap /= np.max(heatmap) if np.max(heatmap) != 0 else 1
    # Resize heatmap to original image size
    heatmap = cv2.resize(heatmap, (img.size[0], img.size[1]))
    heatmap = np.uint8(255 * heatmap)
    heatmap_img = cv2.applyColorMap(heatmap, cv2.COLORMAP_JET)
    # Superimpose heatmap on original image
    orig_img = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
    superimposed_img = cv2.addWeighted(orig_img, 0.6, heatmap_img, 0.4, 0)
    # Save Grad-CAM image
    Image.fromarray(cv2.cvtColor(superimposed_img, cv2.COLOR_BGR2RGB)).save(output_path)
    return output_path 