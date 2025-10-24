document.addEventListener('DOMContentLoaded', function() {
  const hamburger = document.querySelector('.hamburger');
  const navMenu = document.querySelector('.nav-menu');

  hamburger.addEventListener('click', function() {
    navMenu.classList.toggle('active');
  });

  // Enhanced Authentication Form Functionality
  const toggleLink = document.getElementById('toggle-form');
  const formTitle = document.getElementById('form-title');
  const formSubtitle = document.getElementById('form-subtitle');
  const authForm = document.getElementById('auth-form');
  const emailField = document.getElementById('email-field');
  const roleField = document.getElementById('role-field');
  const developerFields = document.getElementById('developer-fields');
  const submitBtn = document.getElementById('submit-btn');
  const submitText = document.getElementById('submit-text');
  const loadingSpinner = document.getElementById('loading-spinner');
  const toggleText = document.getElementById('toggle-link');

  // Role change listener with smooth animation
  const roleSelect = document.getElementById('role');
  if (roleSelect) {
    roleSelect.addEventListener('change', function() {
      if (this.value === 'developer') {
        developerFields.style.display = 'block';
        developerFields.style.animation = 'slideDown 0.3s ease-out';
      } else {
        developerFields.style.animation = 'slideUp 0.3s ease-out';
        setTimeout(() => {
          developerFields.style.display = 'none';
        }, 280);
      }
    });
  }

  // Form submission with loading state
  if (authForm) {
    authForm.addEventListener('submit', function(e) {
      // Show loading state
      submitText.style.display = 'none';
      loadingSpinner.style.display = 'inline-block';
      submitBtn.disabled = true;

      // Add visual feedback
      submitBtn.style.opacity = '0.7';
    });
  }

  // Toggle between login and signup forms with enhanced animations
  if (toggleLink) {
    toggleLink.addEventListener('click', function(e) {
      e.preventDefault();

      const isSignup = formTitle.textContent.includes('Create');

      if (isSignup) {
        // Switch to Login
        formTitle.textContent = 'Welcome to SoftHub';
        formSubtitle.textContent = 'Sign in to your account or create a new one';
        submitText.textContent = 'Sign In';
        submitBtn.value = 'Sign In';
        document.getElementById('form-mode').value = 'login';
        emailField.style.display = 'none';
        roleField.style.display = 'block';
        developerFields.style.display = 'none';

        toggleText.innerHTML = 'Don\'t have an account? <a href="#" id="toggle-form">Create one here</a>';

        // Remove form styling
        authForm.classList.remove('signup-mode');
      } else {
        // Switch to Sign Up
        formTitle.textContent = 'Create Your Account';
        formSubtitle.textContent = 'Join SoftHub and start your journey';
        submitText.textContent = 'Create Account';
        submitBtn.value = 'Sign Up';
        document.getElementById('form-mode').value = 'signup';
        emailField.style.display = 'block';
        roleField.style.display = 'block';

        // Animate fields in
        emailField.style.animation = 'slideDown 0.3s ease-out';
        roleField.style.animation = 'slideDown 0.3s ease-out';

        if (roleSelect && roleSelect.value === 'developer') {
          developerFields.style.display = 'block';
          developerFields.style.animation = 'slideDown 0.3s ease-out';
        }

        toggleText.innerHTML = 'Already have an account? <a href="#" id="toggle-form">Sign in here</a>';

        // Update form styling
        authForm.classList.add('signup-mode');
      }

      // Re-attach event listener to new toggle link
      const newToggleLink = document.getElementById('toggle-form');
      newToggleLink.addEventListener('click', arguments.callee);
    });
  }

  // Password toggle functionality
  const passwordInput = document.getElementById('password');
  const togglePasswordBtn = document.getElementById('toggle-password');
  if (passwordInput && togglePasswordBtn) {
    let isPasswordVisible = false;
    togglePasswordBtn.addEventListener('click', function() {
      isPasswordVisible = !isPasswordVisible;
      passwordInput.type = isPasswordVisible ? 'text' : 'password';
      togglePasswordBtn.textContent = isPasswordVisible ? '🙈' : '👁️';
      togglePasswordBtn.style.color = isPasswordVisible ? '#ff6b6b' : '#007bff';
    });
  }

  // Password strength meter
  if (passwordInput) {
    const strengthBar = document.getElementById('strength-bar');
    const strengthText = document.getElementById('strength-text');
    const barFill = document.createElement('div');
    barFill.className = 'bar-fill';
    strengthBar.appendChild(barFill);

    function calculatePasswordStrength(password) {
      let score = 0;
      if (password.length >= 8) score += 1;
      if (/[a-z]/.test(password)) score += 1;
      if (/[A-Z]/.test(password)) score += 1;
      if (/\d/.test(password)) score += 1;
      if (/[^a-zA-Z\d]/.test(password)) score += 1;
      return score;
    }

    function updateStrength(password) {
      const score = calculatePasswordStrength(password);
      const percentage = (score / 5) * 100;
      barFill.style.width = percentage + '%';

      let color, text;
      if (score < 3) {
        color = '#dc3545';
        text = 'Weak';
      } else if (score < 4) {
        color = '#ffc107';
        text = 'Medium';
      } else {
        color = '#28a745';
        text = 'Strong';
      }

      barFill.style.backgroundColor = color;
      strengthText.textContent = text;
      strengthText.style.color = color;
    }

    passwordInput.addEventListener('input', function() {
      updateStrength(this.value);
    });
  }

  // Add smooth animations for form fields
  const style = document.createElement('style');
  style.textContent = `
    @keyframes slideDown {
      from {
        opacity: 0;
        transform: translateY(-10px);
      }
      to {
        opacity: 1;
        transform: translateY(0);
      }
    }

    @keyframes slideUp {
      from {
        opacity: 1;
        transform: translateY(0);
      }
      to {
        opacity: 0;
        transform: translateY(-10px);
      }
    }

    .signup-mode {
      animation: formExpand 0.3s ease-out;
    }

    @keyframes formExpand {
      from {
        transform: scale(0.98);
      }
      to {
        transform: scale(1);
      }
    }

    /* Enhanced focus states */
    .auth-input:focus {
      animation: inputFocus 0.3s ease-out;
    }

    @keyframes inputFocus {
      0% {
        transform: translateY(0);
      }
      50% {
        transform: translateY(-2px);
      }
      100% {
        transform: translateY(-2px);
      }
    }

    .bar-fill {
      height: 100%;
      border-radius: 3px;
    }
  `;
  document.head.appendChild(style);
});

