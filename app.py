import os
import numpy as np
from PIL import Image
import cv2
from flask import Flask, request, render_template, session, redirect, url_for, send_from_directory
import smtplib
from email.mime.text import MIMEText
from werkzeug.utils import secure_filename
from keras.models import load_model
from unet_model import load_unet_model, segment_tumor
from gradcam import generate_gradcam
from grading import grade_tumor

app = Flask(__name__)
app.secret_key = 'your_secret_key'  # Needed for session

# Load your model
model = load_model('BrainTumor10Epochs.h5')
# Load U-Net model (weights can be specified if available)
unet_model = load_unet_model()
print('Model loaded. Check http://127.0.0.1:5000/')

# Folder setup
UPLOAD_FOLDER = 'uploads'
COMBINED_FOLDER = 'static'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
if not os.path.exists(COMBINED_FOLDER):
    os.makedirs(COMBINED_FOLDER)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['COMBINED_FOLDER'] = COMBINED_FOLDER

# Class mapping
def get_className(classNo):
    if classNo == 0:
        return "No Brain Tumor"
    elif classNo == 1:
        return "Yes Brain Tumor"

# Prediction logic
def getResult(img_path):
    image = cv2.imread(img_path)
    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    image = Image.fromarray(image)
    image = image.resize((64, 64))
    image = np.array(image) / 255.0
    input_img = np.expand_dims(image, axis=0)
    prediction = model.predict(input_img)
    return prediction[0][0]  # Return raw probability

# Combine two images side by side
def combine_images(img1_path, img2_path, output_path):
    img1 = Image.open(img1_path).convert('RGB')
    img2 = Image.open(img2_path).convert('RGB')
    # Resize both to the same height
    base_height = 256
    img1 = img1.resize((int(img1.width * base_height / img1.height), base_height))
    img2 = img2.resize((int(img2.width * base_height / img2.height), base_height))
    # Create new image with combined width
    combined_width = img1.width + img2.width
    combined_img = Image.new('RGB', (combined_width, base_height))
    combined_img.paste(img1, (0, 0))
    combined_img.paste(img2, (img1.width, 0))
    combined_img.save(output_path)
    return output_path

# --- Symptom Rule-based Logic ---
def analyze_symptoms(symptoms, duration):
    # Define medicines for each symptom
    medicine_map = {
        'fever': 'Paracetamol (500mg, 2-3 times a day)',
        'headache': 'Ibuprofen (400mg, as needed)',
        'vomiting': 'Ondansetron (as prescribed)',
        'vision': 'Consult doctor if vision problems persist',
        'seizures': 'Consult neurologist immediately',
        'weakness': 'Vitamin B complex, consult doctor if severe',
    }
    # Collect present symptoms and medicines
    present_symptoms = []
    medicines = []
    for key, value in symptoms.items():
        if value == 'yes':
            present_symptoms.append(key)
            if key in medicine_map:
                medicines.append(medicine_map[key])
    
    if not present_symptoms:
        # All symptoms are 'no', regardless of duration
        return {
            'stage': 'healthy',
            'message': 'You are fine and healthy.',
            'medicines': ['No medicine needed because you don\'t have any symptoms.'],
            'next_action': None
        }
    elif duration < 4:
        return {
            'stage': 'mild',
            'message': 'Your symptoms are likely due to a minor illness.',
            'medicines': medicines,
            'next_action': None
        }
    elif duration > 7:
        # At least one symptom is yes and duration > 7
        return {
            'stage': 'ct',
            'message': 'Symptoms are persistent (>7 days). This could be serious. Please proceed to CT scan for further analysis.',
            'medicines': medicines,
            'next_action': 'ct'
        }
    else:
        return {
            'stage': 'monitor',
            'message': 'Monitor your symptoms. If they worsen or persist, seek medical advice.',
            'medicines': medicines,
            'next_action': None
        }

# Helper for medicine list (reuse from symptom checker)
def get_brain_tumor_medicines():
    return [
        'Dexamethasone (reduces swelling)',
        'Anticonvulsants (for seizures)',
        'Pain relievers (as prescribed)',
        'Consult oncologist for targeted therapy',
    ]

# ============= ROUTES =============

@app.route("/")
def home():
    return render_template("home.html")

@app.route("/send_email", methods=["POST"])
def send_email():
    name = request.form["name"]
    email = request.form["email"]
    subject = request.form["subject"]
    message = request.form["message"]

    sender_email = "sreenupasupuleti143@gmail.com"
    sender_password = "meco immn shea jyve"  # Use App Password from Google
    receiver_email = "sreenupasupuleti143@gmail.com"

    msg = MIMEText(f"Name: {name}\nEmail: {email}\nSubject: {subject}\nMessage: {message}")
    msg["Subject"] = f"Contact Form Submission: {subject}"
    msg["From"] = sender_email
    msg["To"] = receiver_email

    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, receiver_email, msg.as_string())
        server.quit()
        return "Message sent successfully!"
    except Exception as e:
        return f"Error: {e}"

@app.route('/symptom', methods=['GET', 'POST'])
def symptom_checker():
    if request.method == 'POST':
        fever = request.form.get('fever')
        headache = request.form.get('headache')
        vomiting = request.form.get('vomiting')
        vision = request.form.get('vision')
        seizures = request.form.get('seizures')
        weakness = request.form.get('weakness')
        duration = int(request.form.get('duration', 0))
        
        symptoms = {
            'fever': fever,
            'headache': headache,
            'vomiting': vomiting,
            'vision': vision,
            'seizures': seizures,
            'weakness': weakness
        }
        
        result = analyze_symptoms(symptoms, duration)
        session['symptoms'] = symptoms
        session['duration'] = duration
        session['symptom_result'] = result
        
        if result['stage'] == 'ct':
            return render_template('symptom_result.html', 
                                 message=result['message'], 
                                 medicines=result['medicines'], 
                                 next_action='ct')
        else:
            return render_template('symptom_result.html', 
                                 message=result['message'], 
                                 medicines=result['medicines'], 
                                 next_action=None)
    
    return render_template('symptom_checker.html')

@app.route('/ct', methods=['GET', 'POST'])
def ct_upload():
    if request.method == 'POST':
        # If this is an MRI upload after CT positive
        if 'mri_image' in request.files:
            mri_file = request.files['mri_image']
            if not mri_file:
                return 'Please upload an MRI image.'
            mri_filename = secure_filename(mri_file.filename)
            mri_path = os.path.join(app.config['UPLOAD_FOLDER'], mri_filename)
            mri_file.save(mri_path)
            session['mri_image'] = mri_filename
            mri_pred = getResult(mri_path)
            session['mri_pred'] = float(mri_pred)
            
            # --- Segmentation ---
            mask_filename = f"mask_{mri_filename}"
            overlay_filename = f"overlay_{mri_filename}"
            mask_path = os.path.join(app.config['COMBINED_FOLDER'], mask_filename)
            overlay_path = os.path.join(app.config['COMBINED_FOLDER'], overlay_filename)
            segment_tumor(mri_path, unet_model, mask_path, overlay_path)
            session['mri_mask'] = mask_filename
            session['mri_overlay'] = overlay_filename
            
            # --- Grad-CAM ---
            gradcam_filename = f"gradcam_{mri_filename}"
            gradcam_path = os.path.join(app.config['COMBINED_FOLDER'], gradcam_filename)
            generate_gradcam(model, mri_path, gradcam_path)
            session['mri_gradcam'] = gradcam_filename
            
            # --- Grading ---
            grade, explanation = grade_tumor(mask_path, mri_path)
            session['mri_grade'] = grade
            session['mri_grade_explanation'] = explanation
            
            if mri_pred > 0.5:
                medicines = get_brain_tumor_medicines()
                return render_template('mri_result.html', 
                                     prediction='Brain tumor detected in MRI scan.', 
                                     medicines=medicines, 
                                     next_action='fused',
                                     mask=mask_filename, 
                                     overlay=overlay_filename, 
                                     gradcam=gradcam_filename, 
                                     grade=grade, 
                                     explanation=explanation)
            else:
                return render_template('mri_result.html', 
                                     prediction='You are very fine. No brain tumor detected.', 
                                     medicines=None, 
                                     next_action=None,
                                     mask=mask_filename, 
                                     overlay=overlay_filename, 
                                     gradcam=gradcam_filename, 
                                     grade=grade, 
                                     explanation=explanation)
        
        # Normal CT upload
        ct_file = request.files['ct_image']
        if not ct_file:
            return 'Please upload a CT image.'
        ct_filename = secure_filename(ct_file.filename)
        ct_path = os.path.join(app.config['UPLOAD_FOLDER'], ct_filename)
        ct_file.save(ct_path)
        session['ct_image'] = ct_filename
        ct_pred = getResult(ct_path)
        session['ct_pred'] = float(ct_pred)
        
        if ct_pred > 0.5:
            # Tumor detected - perform all analysis
            # --- Segmentation ---
            mask_filename = f"mask_{ct_filename}"
            overlay_filename = f"overlay_{ct_filename}"
            mask_path = os.path.join(app.config['COMBINED_FOLDER'], mask_filename)
            overlay_path = os.path.join(app.config['COMBINED_FOLDER'], overlay_filename)
            segment_tumor(ct_path, unet_model, mask_path, overlay_path)
            session['ct_mask'] = mask_filename
            session['ct_overlay'] = overlay_filename
            
            # --- Grad-CAM ---
            gradcam_filename = f"gradcam_{ct_filename}"
            gradcam_path = os.path.join(app.config['COMBINED_FOLDER'], gradcam_filename)
            generate_gradcam(model, ct_path, gradcam_path)
            session['ct_gradcam'] = gradcam_filename
            
            # --- Grading ---
            grade, explanation = grade_tumor(mask_path, ct_path)
            session['ct_grade'] = grade
            session['ct_grade_explanation'] = explanation
            
            medicines = get_brain_tumor_medicines()
            return render_template('ct_result.html', 
                                 prediction='Brain tumor detected in CT scan.', 
                                 medicines=medicines, 
                                 next_action='mri',
                                 mask=mask_filename, 
                                 overlay=overlay_filename, 
                                 gradcam=gradcam_filename, 
                                 grade=grade, 
                                 explanation=explanation,
                                 ct_prob=round(float(ct_pred)*100, 2))
        else:
            # No tumor - just show healthy message
            return render_template('ct_result.html', 
                                 prediction='Your brain is healthy.', 
                                 medicines=None, 
                                 next_action=None,
                                 mask=None, 
                                 overlay=None, 
                                 gradcam=None, 
                                 grade=None, 
                                 explanation=None, 
                                 ct_prob=round(float(ct_pred)*100, 2))
    
    return render_template('ct_upload.html')

@app.route('/mri', methods=['GET', 'POST'])
def mri_upload():
    if request.method == 'POST':
        mri_file = request.files['mri_image']
        if not mri_file:
            return 'Please upload an MRI image.'
        mri_filename = secure_filename(mri_file.filename)
        mri_path = os.path.join(app.config['UPLOAD_FOLDER'], mri_filename)
        mri_file.save(mri_path)
        session['mri_image'] = mri_filename
        mri_pred = getResult(mri_path)
        session['mri_pred'] = float(mri_pred)
        
        if mri_pred > 0.5:
            # Tumor detected - perform all analysis
            # --- Segmentation ---
            mask_filename = f"mask_{mri_filename}"
            overlay_filename = f"overlay_{mri_filename}"
            mask_path = os.path.join(app.config['COMBINED_FOLDER'], mask_filename)
            overlay_path = os.path.join(app.config['COMBINED_FOLDER'], overlay_filename)
            segment_tumor(mri_path, unet_model, mask_path, overlay_path)
            session['mri_mask'] = mask_filename
            session['mri_overlay'] = overlay_filename
            
            # --- Grad-CAM ---
            gradcam_filename = f"gradcam_{mri_filename}"
            gradcam_path = os.path.join(app.config['COMBINED_FOLDER'], gradcam_filename)
            generate_gradcam(model, mri_path, gradcam_path)
            session['mri_gradcam'] = gradcam_filename
            
            # --- Grading ---
            grade, explanation = grade_tumor(mask_path, mri_path)
            session['mri_grade'] = grade
            session['mri_grade_explanation'] = explanation
            
            medicines = get_brain_tumor_medicines()
            return render_template('mri_result.html', 
                                 prediction='Brain tumor detected in MRI scan.', 
                                 medicines=medicines, 
                                 next_action='fused',
                                 mask=mask_filename, 
                                 overlay=overlay_filename, 
                                 gradcam=gradcam_filename, 
                                 grade=grade, 
                                 explanation=explanation,
                                 mri_prob=round(float(mri_pred)*100, 2))
        else:
            # No tumor - just show healthy message
            return render_template('mri_result.html', 
                                 prediction='Your brain is healthy and you are fine.', 
                                 medicines=None, 
                                 next_action=None,
                                 mask=None, 
                                 overlay=None, 
                                 gradcam=None, 
                                 grade=None, 
                                 explanation=None, 
                                 mri_prob=round(float(mri_pred)*100, 2))
    
    return render_template('mri_upload.html')

@app.route('/fused_upload', methods=['GET', 'POST'])
def fused_upload():
    if request.method == 'POST':
        ct_file = request.files.get('ct_image')
        mri_file = request.files.get('mri_image')
        
        if not ct_file or not mri_file:
            return 'Please upload both CT and MRI images.'
        
        # Save CT image
        ct_filename = secure_filename(ct_file.filename)
        ct_path = os.path.join(app.config['UPLOAD_FOLDER'], ct_filename)
        ct_file.save(ct_path)
        session['fused_ct_image'] = ct_filename
        
        # Save MRI image
        mri_filename = secure_filename(mri_file.filename)
        mri_path = os.path.join(app.config['UPLOAD_FOLDER'], mri_filename)
        mri_file.save(mri_path)
        session['fused_mri_image'] = mri_filename
        
        # Get predictions
        ct_pred = getResult(ct_path)
        mri_pred = getResult(mri_path)
        session['fused_ct_pred'] = float(ct_pred)
        session['fused_mri_pred'] = float(mri_pred)
        ct_prob = round(float(ct_pred)*100, 2)
        mri_prob = round(float(mri_pred)*100, 2)
        
        ct_positive = ct_pred > 0.5
        mri_positive = mri_pred > 0.5
        mri_high_conf = mri_prob > 70
        
        # Perform analysis only if tumor is detected in either scan
        if ct_positive:
            # --- Segmentation for CT ---
            ct_mask_filename = f"mask_{ct_filename}"
            ct_overlay_filename = f"overlay_{ct_filename}"
            ct_mask_path = os.path.join(app.config['COMBINED_FOLDER'], ct_mask_filename)
            ct_overlay_path = os.path.join(app.config['COMBINED_FOLDER'], ct_overlay_filename)
            segment_tumor(ct_path, unet_model, ct_mask_path, ct_overlay_path)
            session['fused_ct_mask'] = ct_mask_filename
            session['fused_ct_overlay'] = ct_overlay_filename
            
            # --- Grad-CAM for CT ---
            ct_gradcam_filename = f"gradcam_{ct_filename}"
            ct_gradcam_path = os.path.join(app.config['COMBINED_FOLDER'], ct_gradcam_filename)
            generate_gradcam(model, ct_path, ct_gradcam_path)
            session['fused_ct_gradcam'] = ct_gradcam_filename
        else:
            session['fused_ct_mask'] = None
            session['fused_ct_overlay'] = None
            session['fused_ct_gradcam'] = None
            
        if mri_positive or mri_high_conf:
            # --- Segmentation for MRI ---
            mri_mask_filename = f"mask_{mri_filename}"
            mri_overlay_filename = f"overlay_{mri_filename}"
            mri_mask_path = os.path.join(app.config['COMBINED_FOLDER'], mri_mask_filename)
            mri_overlay_path = os.path.join(app.config['COMBINED_FOLDER'], mri_overlay_filename)
            segment_tumor(mri_path, unet_model, mri_mask_path, mri_overlay_path)
            session['fused_mri_mask'] = mri_mask_filename
            session['fused_mri_overlay'] = mri_overlay_filename
            
            # --- Grad-CAM for MRI ---
            mri_gradcam_filename = f"gradcam_{mri_filename}"
            mri_gradcam_path = os.path.join(app.config['COMBINED_FOLDER'], mri_gradcam_filename)
            generate_gradcam(model, mri_path, mri_gradcam_path)
            session['fused_mri_gradcam'] = mri_gradcam_filename
        else:
            session['fused_mri_mask'] = None
            session['fused_mri_overlay'] = None
            session['fused_mri_gradcam'] = None
        
        # --- Grading ---
        ct_grade = ct_explanation = None
        mri_grade = mri_explanation = None
        grade = explanation = None
        
        if ct_positive:
            ct_mask_path = os.path.join(app.config['COMBINED_FOLDER'], session['fused_ct_mask']) if session['fused_ct_mask'] else None
            if ct_mask_path and os.path.exists(ct_mask_path):
                ct_grade, ct_explanation = grade_tumor(ct_mask_path, ct_path)
                
        if mri_positive or mri_high_conf:
            mri_mask_path = os.path.join(app.config['COMBINED_FOLDER'], session['fused_mri_mask']) if session['fused_mri_mask'] else None
            if mri_mask_path and os.path.exists(mri_mask_path):
                mri_grade, mri_explanation = grade_tumor(mri_mask_path, mri_path)
                
        if ct_positive and (mri_positive or mri_high_conf):
            grade, explanation = mri_grade, mri_explanation
        elif ct_positive:
            grade, explanation = ct_grade, ct_explanation
        elif mri_positive or mri_high_conf:
            grade, explanation = mri_grade, mri_explanation
        # else: both negative, no grading
        
        # Create combined image
        combined_filename = f"combined_{ct_filename.split('.')[0]}_{mri_filename.split('.')[0]}.jpg"
        combined_path = os.path.join(app.config['COMBINED_FOLDER'], combined_filename)
        combine_images(ct_path, mri_path, combined_path)
        session['combined_image'] = combined_filename
        
        # Decide result logic
        if ct_positive and (mri_positive or mri_high_conf):
            avg_pred = (float(ct_pred) + float(mri_pred)) / 2
            message = 'Brain tumor detected in both CT and MRI scans. Please consult the doctor for clarity on treatment.'
            medicines = get_brain_tumor_medicines()
            return render_template('fused_result.html', 
                                   message=message, 
                                   medicines=medicines,
                                   ct_mask=session['fused_ct_mask'], 
                                   ct_overlay=session['fused_ct_overlay'], 
                                   ct_gradcam=session['fused_ct_gradcam'],
                                   mri_mask=session['fused_mri_mask'], 
                                   mri_overlay=session['fused_mri_overlay'], 
                                   mri_gradcam=session['fused_mri_gradcam'],
                                   grade=grade, 
                                   explanation=explanation,
                                   ct_prob=ct_prob, mri_prob=mri_prob, avg_prob=round(avg_pred*100,2),
                                   ct_positive=True, mri_positive=True,
                                   ct_grade=ct_grade, ct_explanation=ct_explanation,
                                   mri_grade=mri_grade, mri_explanation=mri_explanation,
                                   combined_image=combined_filename)
        elif (mri_positive or mri_high_conf) and not ct_positive:
            # MRI is positive or high confidence, CT is negative
            if mri_high_conf and not mri_positive:
                message = f"MRI scan is negative but has high confidence ({mri_prob}%). MRI is more reliable for brain tumor detection. Brain tumor is likely present."
            else:
                message = None
            return render_template('fused_result.html',
                                   message=message,
                                   medicines=get_brain_tumor_medicines(),
                                   ct_mask=session['fused_ct_mask'],
                                   ct_overlay=session['fused_ct_overlay'],
                                   ct_gradcam=session['fused_ct_gradcam'],
                                   mri_mask=session['fused_mri_mask'],
                                   mri_overlay=session['fused_mri_overlay'],
                                   mri_gradcam=session['fused_mri_gradcam'],
                                   grade=grade,
                                   explanation=explanation,
                                   ct_prob=ct_prob, mri_prob=mri_prob, avg_prob=None,
                                   ct_positive=False, mri_positive=True,
                                   ct_grade=ct_grade, ct_explanation=ct_explanation,
                                   mri_grade=mri_grade, mri_explanation=mri_explanation,
                                   combined_image=combined_filename)
        elif ct_positive and not (mri_positive or mri_high_conf):
            # CT is positive, MRI is negative and not high confidence
            message = "CT scan detected a brain tumor, but MRI scan did not. Please consult your doctor for further evaluation."
            return render_template('fused_result.html',
                                   message=message,
                                   medicines=get_brain_tumor_medicines(),
                                   ct_mask=session['fused_ct_mask'],
                                   ct_overlay=session['fused_ct_overlay'],
                                   ct_gradcam=session['fused_ct_gradcam'],
                                   mri_mask=session['fused_mri_mask'],
                                   mri_overlay=session['fused_mri_overlay'],
                                   mri_gradcam=session['fused_mri_gradcam'],
                                   grade=grade,
                                   explanation=explanation,
                                   ct_prob=ct_prob, mri_prob=mri_prob, avg_prob=None,
                                   ct_positive=True, mri_positive=False,
                                   ct_grade=ct_grade, ct_explanation=ct_explanation,
                                   mri_grade=mri_grade, mri_explanation=mri_explanation,
                                   combined_image=combined_filename)
        else:
            # Both negative
            message = 'Your brain is healthy and you are fine.'
            return render_template('fused_result.html', 
                                   message=message, 
                                   medicines=None,
                                   ct_mask=None, 
                                   ct_overlay=None, 
                                   ct_gradcam=None,
                                   mri_mask=None, 
                                   mri_overlay=None, 
                                   mri_gradcam=None,
                                   grade=None, 
                                   explanation=None,
                                   ct_prob=ct_prob, mri_prob=mri_prob, avg_prob=None,
                                   ct_positive=False, mri_positive=False,
                                   ct_grade=None, ct_explanation=None,
                                   mri_grade=None, mri_explanation=None,
                                   combined_image=combined_filename)
    
    return render_template('fused_upload.html')

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

if __name__ == '__main__':
    app.run(debug=True)