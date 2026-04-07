// DOM Elements
const navLinks = document.querySelector('.nav-links');
const burger = document.querySelector('.burger');
const nav = document.querySelector('nav');
const header = document.querySelector('header');
const sections = document.querySelectorAll('.section');
const contactForm = document.getElementById('contactForm');
const detectionForm = document.getElementById('detectionForm');
const detectionResult = document.getElementById('detectionResult');
const resultText = document.getElementById('resultText');
const loginForm = document.getElementById('loginForm');
const dashboardSection = document.getElementById('dashboard');

// --- Sign Up & Login Modal Logic ---
const openSignupModalBtn = document.getElementById('openSignupModal');
const signupModal = document.getElementById('signupModal');
const closeSignupModalBtn = document.getElementById('closeSignupModal');
const signupForm = document.getElementById('signupForm');
const signupError = document.getElementById('signupError');
const signupSuccess = document.getElementById('signupSuccess');
const loginError = document.getElementById('loginError');

// Helper: get users from localStorage
function getUsers() {
    return JSON.parse(localStorage.getItem('btai_users') || '{}');
}
function setUsers(users) {
    localStorage.setItem('btai_users', JSON.stringify(users));
}

// Mobile Navigation Toggle
burger.addEventListener('click', () => {
    navLinks.classList.toggle('active');
    burger.classList.toggle('toggle');
});

// Close mobile menu when clicking a link
navLinks.querySelectorAll('a').forEach(link => {
    link.addEventListener('click', () => {
        navLinks.classList.remove('active');
        burger.classList.remove('toggle');
    });
});

// Smooth Scroll
navLinks.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function(e) {
        const targetId = this.getAttribute('href');
        if (targetId !== '#' && targetId !== '#dashboard') {
            e.preventDefault();
            const targetElement = document.querySelector(targetId);
            if (targetElement) {
                window.scrollTo({
                    top: targetElement.offsetTop - 80,
                    behavior: 'smooth'
                });
            }
        }
    });
});

// Sticky Header & Reveal on Scroll
window.addEventListener('scroll', () => {
    if (window.scrollY > 100) {
        header.classList.add('scrolled');
    } else {
        header.classList.remove('scrolled');
    }
    sections.forEach(section => {
        const sectionTop = section.getBoundingClientRect().top;
        const windowHeight = window.innerHeight;
        if (sectionTop < windowHeight * 0.75) {
            section.classList.add('appear');
        }
    });
});

// Form Submission: Contact
if (contactForm) {
    contactForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const name = document.getElementById('name').value;
        const email = document.getElementById('email').value;
        const subject = document.getElementById('subject').value;
        const message = document.getElementById('message').value;
        if (name && email && subject && message) {
            alert('Thank you for your message. We will get back to you soon!');
            contactForm.reset();
        }
    });
}

// Detection Form Submission (Enhanced AI Result)
if (detectionForm) {
    const scanUpload = document.getElementById('scanUpload');
    const detectionLoading = document.getElementById('detectionLoading');
    const resultImage = document.getElementById('resultImage');
    const aiConfidence = document.getElementById('aiConfidence');
    const doctorRecommendation = document.getElementById('doctorRecommendation');
    const downloadReportBtn = document.getElementById('downloadReportBtn');
    let uploadedImageDataUrl = '';

    // Image preview on file select
    scanUpload.addEventListener('change', function(e) {
        const file = e.target.files[0];
        if (file && file.type.startsWith('image/')) {
            const reader = new FileReader();
            reader.onload = function(evt) {
                uploadedImageDataUrl = evt.target.result;
                resultImage.src = uploadedImageDataUrl;
                resultImage.style.display = 'block';
            };
            reader.readAsDataURL(file);
        } else {
            resultImage.src = '';
            resultImage.style.display = 'none';
            uploadedImageDataUrl = '';
        }
    });

    detectionForm.addEventListener('submit', (e) => {
        e.preventDefault();
        detectionResult.style.display = 'none';
        detectionLoading.style.display = 'flex';
        // Reset progress bar
        const progress = detectionLoading.querySelector('.progress');
        progress.style.width = '0%';
        let progressVal = 0;
        let progressInterval = setInterval(() => {
            progressVal += Math.random() * 20 + 10;
            if (progressVal >= 100) progressVal = 100;
            progress.style.width = progressVal + '%';
            if (progressVal >= 100) {
                clearInterval(progressInterval);
                setTimeout(showDetectionResult, 500);
            }
        }, 400);
    });

    function showDetectionResult() {
        detectionLoading.style.display = 'none';
        detectionResult.style.display = 'block';
        detectionResult.focus();
        // Show image preview if available
        if (uploadedImageDataUrl) {
            resultImage.src = uploadedImageDataUrl;
            resultImage.style.display = 'block';
        } else {
            resultImage.src = '';
            resultImage.style.display = 'none';
        }
        // Simulation AI result
        const possibleResults = [
            'No tumor detected.',
            'Possible benign tumor detected.',
            'Suspicious region detected. Analysis needed.',
            'High probability of tumor detected.'
        ];
        const doctorRecommendations = [
            'Continue regular checkups.',
            'Schedule a follow-up MRI in 3 months.',
            'Consult a neurologist soon.',
            'Immediate consultation recommended.'
        ];
        const randomIdx = Math.floor(Math.random() * possibleResults.length);
        const confidence = (Math.random() * 40 + 60).toFixed(1); // 60-100%
        resultText.textContent = possibleResults[randomIdx];
        aiConfidence.textContent = confidence + '%';
        doctorRecommendation.textContent = doctorRecommendations[randomIdx];
        // Show download button
        downloadReportBtn.style.display = 'inline-block';

        // --- NEW: Save to LocalStorage for Doctor Board ---
        const user = JSON.parse(sessionStorage.getItem('btai_current_user') || '{"name": "Anonymous"}');
        const reports = getReports();
        reports.push({
            patientName: user.name,
            result: possibleResults[randomIdx],
            confidence: confidence + '%',
            recommendation: doctorRecommendations[randomIdx],
            date: new Date().toISOString(),
            status: 'Pending',
            comment: ''
        });
        setReports(reports);
    }

    // Download Report (simulate PDF/image)
    downloadReportBtn.addEventListener('click', function() {
        // For demo: download a simple text file with the result
        const report = `Brain Tumor AI Detection Report\n\nResult: ${resultText.textContent}\nAI Confidence: ${aiConfidence.textContent}\nDoctor Recommendation: ${doctorRecommendation.textContent}`;
        const blob = new Blob([report], { type: 'text/plain' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'BrainTumorAI_Report.txt';
        document.body.appendChild(a);
        a.click();
        setTimeout(() => {
            document.body.removeChild(a);
            URL.revokeObjectURL(url);
        }, 100);
    });
}

// Login/Sign-Up Flow
if (loginForm) {
    loginForm.addEventListener('submit', (e) => {
        e.preventDefault();
        // Fake login: always succeed
        showDashboard();
    });
}

// Report storage helpers
function getReports() {
    return JSON.parse(localStorage.getItem('btai_reports') || '[]');
}
function setReports(reports) {
    localStorage.setItem('btai_reports', JSON.stringify(reports));
}

function showDashboard() {
    // Get current user from sessionStorage
    const user = JSON.parse(sessionStorage.getItem('btai_current_user') || 'null');
    if (!user) return;
    // Hide all sections except dashboard
    sections.forEach(section => {
        if (section.id !== 'dashboard') {
            section.style.display = 'none';
        }
    });
    dashboardSection.style.display = 'block';
    // Show user info
    const userInfo = document.getElementById('dashboardUserInfo');
    const welcome = document.getElementById('dashboardWelcome');
    if (userInfo && welcome) {
        userInfo.innerHTML = `<strong>Name:</strong> ${user.name} <br><strong>Role:</strong> ${user.role.charAt(0).toUpperCase() + user.role.slice(1)}`;
        welcome.textContent = `Welcome, ${user.name}!`;
    }
    // Show/hide role-based dashboard
    const patientDash = document.getElementById('patientDashboard');
    const doctorDash = document.getElementById('doctorDashboard');
    if (user.role === 'patient') {
        if (patientDash) patientDash.style.display = 'flex';
        if (doctorDash) doctorDash.style.display = 'none';
    } else if (user.role === 'doctor') {
        if (patientDash) patientDash.style.display = 'none';
        if (doctorDash) doctorDash.style.display = 'flex';
        loadPatientCases();
    }
    // Add logout button if not present
    if (!document.getElementById('logoutBtn')) {
        const logoutBtn = document.createElement('button');
        logoutBtn.id = 'logoutBtn';
        logoutBtn.textContent = 'LOGOUT';
        logoutBtn.className = 'btn btn-primary'; // Changed to PRIMARY as per screenshot
        logoutBtn.style.margin = '40px auto 0';
        logoutBtn.style.display = 'block';
        logoutBtn.style.width = '200px';
        dashboardSection.appendChild(logoutBtn);
        logoutBtn.addEventListener('click', logoutDashboard);
    }
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

function loadPatientCases() {
    const doctorReports = document.getElementById('doctorReports');
    if (!doctorReports) return;
    
    const reports = getReports();
    if (reports.length === 0) {
        doctorReports.innerHTML = '<div class="no-cases">No patient cases found.</div>';
        return;
    }

    let html = `
        <div class="cases-table-container">
            <table class="cases-table">
                <thead>
                    <tr>
                        <th>Date</th>
                        <th>Patient</th>
                        <th>AI Result</th>
                        <th>Status</th>
                        <th>Action</th>
                    </tr>
                </thead>
                <tbody>
    `;

    reports.sort((a, b) => new Date(b.date) - new Date(a.date)).forEach((report, index) => {
        const statusClass = report.status === 'Reviewed' ? 'status-reviewed' : 'status-pending';
        html += `
            <tr>
                <td>${new Date(report.date).toLocaleDateString()}</td>
                <td>${report.patientName}</td>
                <td>${report.result}</td>
                <td><span class="status-badge ${statusClass}">${report.status}</span></td>
                <td>
                    <button class="btn btn-sm btn-review" onclick="openReviewModal(${index})">
                        ${report.status === 'Reviewed' ? 'View' : 'Add Comment'}
                    </button>
                    ${report.status === 'Reviewed' ? '<button class="btn btn-sm btn-delete" onclick="deleteCase('+index+')"><i class="fas fa-trash"></i></button>' : ''}
                </td>
            </tr>
        `;
    });

    html += '</tbody></table></div>';
    doctorReports.innerHTML = html;
}

// Global scope for onclick handlers
window.openReviewModal = function(index) {
    const reports = getReports();
    const report = reports[index];
    const user = JSON.parse(sessionStorage.getItem('btai_current_user'));
    
    // Create/Show Modal
    let modal = document.getElementById('reviewModal');
    if (!modal) {
        modal = document.createElement('div');
        modal.id = 'reviewModal';
        modal.className = 'modal';
        document.body.appendChild(modal);
    }

    modal.innerHTML = `
        <div class="modal-content review-modal-content">
            <span class="modal-close" onclick="document.getElementById('reviewModal').style.display='none'">&times;</span>
            <h2>Review Patient Case</h2>
            <div class="report-details">
                <p><strong>Patient:</strong> ${report.patientName}</p>
                <p><strong>AI Detection:</strong> ${report.result}</p>
                <p><strong>Confidence:</strong> ${report.confidence}</p>
                <hr>
                <div class="form-group">
                    <label for="doctorComment">Medical Comments:</label>
                    <textarea id="doctorComment" ${report.status === 'Reviewed' ? 'readonly' : ''} placeholder="Provide your medical analysis here..."> ${report.comment || ''}</textarea>
                </div>
                ${report.status === 'Pending' ? `
                    <button class="btn btn-primary" onclick="submitReview(${index})">Submit Review & Mark Done</button>
                ` : `
                    <div class="reviewed-info">Reviewed by Dr. ${report.doctorName} on ${report.reviewDate}</div>
                `}
            </div>
        </div>
    `;
    modal.style.display = 'block';
};

window.submitReview = function(index) {
    const comment = document.getElementById('doctorComment').value.trim();
    if (!comment) {
        alert('Please provide a comment before submitting.');
        return;
    }
    const reports = getReports();
    const user = JSON.parse(sessionStorage.getItem('btai_current_user'));
    
    reports[index].comment = comment;
    reports[index].status = 'Reviewed';
    reports[index].doctorName = user.name;
    reports[index].reviewDate = new Date().toLocaleDateString();
    
    setReports(reports);
    document.getElementById('reviewModal').style.display = 'none';
    loadPatientCases();
    alert('Review submitted successfully!');
};

window.deleteCase = function(index) {
    if (confirm('Are you sure you want to delete this case?')) {
        const reports = getReports();
        reports.splice(index, 1);
        setReports(reports);
        loadPatientCases();
    }
};

function logoutDashboard() {
    // Show all sections except dashboard
    sections.forEach(section => {
        if (section.id !== 'dashboard') {
            section.style.display = '';
        }
    });
    dashboardSection.style.display = 'none';
    sessionStorage.removeItem('btai_current_user');
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// Dashboard nav link
const dashboardNavLink = document.querySelector('a[href="#dashboard"]');
if (dashboardNavLink) {
    dashboardNavLink.addEventListener('click', function(e) {
        e.preventDefault();
        showDashboard();
    });
}

// Open/close modal
if (openSignupModalBtn && signupModal && closeSignupModalBtn) {
    openSignupModalBtn.addEventListener('click', e => {
        e.preventDefault();
        signupModal.style.display = 'block';
        signupForm.reset();
        signupError.style.display = 'none';
        signupSuccess.style.display = 'none';
        setTimeout(() => {
            document.getElementById('signupName').focus();
        }, 100);
    });
    closeSignupModalBtn.addEventListener('click', () => {
        signupModal.style.display = 'none';
    });
    // Close on overlay click
    signupModal.addEventListener('click', e => {
        if (e.target === signupModal) signupModal.style.display = 'none';
    });
    // Close on Escape
    window.addEventListener('keydown', e => {
        if (e.key === 'Escape' && signupModal.style.display === 'block') {
            signupModal.style.display = 'none';
        }
    });
}

// Sign Up logic
if (signupForm) {
    signupForm.addEventListener('submit', e => {
        e.preventDefault();
        signupError.style.display = 'none';
        signupSuccess.style.display = 'none';
        const name = document.getElementById('signupName').value.trim();
        const email = document.getElementById('signupEmail').value.trim().toLowerCase();
        const password = document.getElementById('signupPassword').value;
        const role = document.getElementById('signupUserType').value;
        if (!name || !email || !password || !role) {
            signupError.textContent = 'All fields are required.';
            signupError.style.display = 'block';
            return;
        }
        const users = getUsers();
        if (users[email]) {
            signupError.textContent = 'This email is already registered. Please log in.';
            signupError.style.display = 'block';
            return;
        }
        users[email] = { name, password, role };
        setUsers(users);
        signupSuccess.textContent = 'Sign up successful! You can now log in.';
        signupSuccess.style.display = 'block';
        signupForm.reset();
        setTimeout(() => {
            signupModal.style.display = 'none';
        }, 1200);
    });
}

// Login logic
if (loginForm) {
    loginForm.addEventListener('submit', e => {
        e.preventDefault();
        loginError.style.display = 'none';
        const email = document.getElementById('loginEmail').value.trim().toLowerCase();
        const password = document.getElementById('loginPassword').value;
        const role = document.getElementById('userType').value;
        const users = getUsers();
        if (!users[email]) {
            loginError.textContent = 'This email is not registered. Please sign up first.';
            loginError.style.display = 'block';
            return;
        }
        if (users[email].password !== password) {
            loginError.textContent = 'Incorrect password.';
            loginError.style.display = 'block';
            return;
        }
        if (users[email].role !== role) {
            loginError.textContent = `This account is registered as a ${users[email].role}. Please select the correct role.`;
            loginError.style.display = 'block';
            return;
        }
        // Store current user in sessionStorage
        sessionStorage.setItem('btai_current_user', JSON.stringify({ email, ...users[email] }));
        loginForm.reset();
        loginError.style.display = 'none';
        showDashboard();
    });
}

// Form Input Animation
Array.from(document.querySelectorAll('.form-group input, .form-group textarea')).forEach(input => {
    input.addEventListener('focus', () => {
        input.parentElement.classList.add('focused');
    });
    input.addEventListener('blur', () => {
        if (input.value === '') {
            input.parentElement.classList.remove('focused');
        }
    });
});

// Accessibility: Close mobile nav with Escape
window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
        navLinks.classList.remove('active');
        burger.classList.remove('toggle');
    }
});