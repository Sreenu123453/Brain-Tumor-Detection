import numpy as np
from PIL import Image

def grade_tumor(mask_path, image_path=None):
    # Load mask
    mask = Image.open(mask_path).convert('L')
    mask_np = np.array(mask)
    tumor_area = np.sum(mask_np > 128)
    total_area = mask_np.shape[0] * mask_np.shape[1]
    tumor_ratio = tumor_area / total_area
    # Simple grading rules (customize as needed)
    if tumor_ratio < 0.01:
        grade = 'Grade I (Low)'
        explanation = 'Very small tumor region detected.'
    elif tumor_ratio < 0.05:
        grade = 'Grade II (Moderate)'
        explanation = 'Moderate tumor size.'
    elif tumor_ratio < 0.15:
        grade = 'Grade III (High)'
        explanation = 'Large tumor region detected.'
    else:
        grade = 'Grade IV (Very High)'
        explanation = 'Very large tumor region detected.'
    return grade, explanation 