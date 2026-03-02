// Authentication JavaScript

document.addEventListener('DOMContentLoaded', () => {
    const loginForm = document.getElementById('loginForm');
    const roleButtons = document.querySelectorAll('.role-btn');
    const selectedRoleInput = document.getElementById('selectedRole');
    const statusMessage = document.getElementById('statusMessage');
    const faceLoginBtn = document.getElementById('faceLoginBtn');

    // Role selection
    roleButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            roleButtons.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            selectedRoleInput.value = btn.dataset.role;
        });
    });

    // Traditional login form submission
    loginForm.addEventListener('submit', async (e) => {
        e.preventDefault();

        const formData = {
            user_id: document.getElementById('user_id').value.trim(),
            email: document.getElementById('email').value.trim(),
            password: document.getElementById('password').value,
            role: selectedRoleInput.value
        };

        // Validate
        if (!formData.user_id || !formData.password) {
            showStatus('Please fill in all required fields', 'error');
            return;
        }

        try {
            showStatus('Logging in...', 'info');

            const response = await fetch('/login', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(formData)
            });

            const data = await response.json();

            if (data.success) {
                showStatus('Login successful! Redirecting...', 'success');
                setTimeout(() => {
                    window.location.href = data.redirect || '/';
                }, 1000);
            } else {
                showStatus(data.message || 'Login failed', 'error');
            }
        } catch (error) {
            console.error('Login error:', error);
            showStatus('An error occurred. Please try again.', 'error');
        }
    });

    // Face login button
    if (faceLoginBtn) {
        faceLoginBtn.addEventListener('click', () => {
            const role = selectedRoleInput.value;
            window.location.href = `/face_login?role=${role}`;
        });
    }

    function showStatus(message, type) {
        statusMessage.textContent = message;
        statusMessage.className = `status-message ${type}`;
        statusMessage.style.display = 'block';

        if (type === 'success') {
            setTimeout(() => {
                statusMessage.style.display = 'none';
            }, 3000);
        }
    }
});
// Ensure user_id input is always enabled
document.addEventListener('DOMContentLoaded', function() {
    const userIdInput = document.getElementById('user_id');
    if (userIdInput) {
        userIdInput.disabled = false;
        userIdInput.readOnly = false;
        userIdInput.style.pointerEvents = 'auto';
        userIdInput.style.opacity = '1';
    }
});
