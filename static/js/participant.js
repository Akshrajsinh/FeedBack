/**
 * Participant Feedback Form - Single-Question Animated Wizard Engine
 */

let currentStep = 0;
let totalSteps = 0;

document.addEventListener('DOMContentLoaded', function() {
  // Generate or retrieve browser token for duplicate prevention
  let browserToken = localStorage.getItem('fb_browser_token');
  if (!browserToken) {
    browserToken = 'bt_' + Math.random().toString(36).substring(2, 15) + Math.random().toString(36).substring(2, 15);
    localStorage.setItem('fb_browser_token', browserToken);
  }
  
  const tokenInput = document.getElementById('browser_token');
  if (tokenInput) {
    tokenInput.value = browserToken;
  }

  // Circular Score Animation (Thank You Page)
  const circleFill = document.querySelector('.circle-progress-fill');
  if (circleFill) {
    const targetScore = parseFloat(circleFill.getAttribute('data-score') || '0');
    const maxOffset = 440;
    const offset = maxOffset - (maxOffset * targetScore / 100);
    setTimeout(() => {
      circleFill.style.strokeDashoffset = offset;
    }, 200);
  }

  // Initialize Wizard Stepper if present
  const stepCards = document.querySelectorAll('.form-step-card');
  if (stepCards.length > 0) {
    totalSteps = stepCards.length - 1; // Step 0 is Participant Info, Steps 1..N are Questions
    updateWizardUI();
  }
});

function validateCurrentStep() {
  const currentCard = document.getElementById(`step-${currentStep}`);
  if (!currentCard) return true;

  if (currentStep === 0) {
    const nameInput = document.getElementById('input_full_name');
    if (nameInput && !nameInput.value.trim()) {
      nameInput.focus();
      nameInput.classList.add('is-invalid');
      showToast('error', 'Please enter your Full Name to continue.');
      return false;
    } else if (nameInput) {
      nameInput.classList.remove('is-invalid');
    }
    return true;
  }

  // Check if step is marked required
  const isRequiredStep = currentCard.getAttribute('data-required') === 'true';
  if (isRequiredStep) {
    const inputs = currentCard.querySelectorAll('input[type="radio"], input[type="checkbox"], input[type="text"], select, textarea');
    if (inputs.length > 0) {
      const inputType = inputs[0].type;
      let hasValue = false;

      if (inputType === 'radio') {
        const checkedRadio = currentCard.querySelector('input[type="radio"]:checked');
        if (checkedRadio) hasValue = true;
      } else if (inputType === 'checkbox') {
        const checkedBox = currentCard.querySelector('input[type="checkbox"]:checked');
        if (checkedBox) hasValue = true;
      } else {
        if (inputs[0].value.trim()) hasValue = true;
      }

      if (!hasValue) {
        showToast('warning', 'Please answer this question before proceeding to Next.');
        return false;
      }
    }
  }

  return true;
}

function navigateStep(direction) {
  if (direction === 1 && !validateCurrentStep()) {
    return;
  }

  const nextStep = currentStep + direction;
  if (nextStep < 0 || nextStep > totalSteps) return;

  const currentCard = document.getElementById(`step-${currentStep}`);
  const nextCard = document.getElementById(`step-${nextStep}`);

  if (currentCard && nextCard) {
    currentCard.classList.remove('active-step');
    currentStep = nextStep;

    setTimeout(() => {
      nextCard.classList.add('active-step');
      updateWizardUI();
      window.scrollTo({ top: 80, behavior: 'smooth' });
    }, 150);
  }
}

function updateWizardUI() {
  const badge = document.getElementById('stepCounterBadge');
  const percentText = document.getElementById('stepPercentText');
  const progressBar = document.getElementById('formProgressBar');
  
  const prevBtn = document.getElementById('prevStepBtn');
  const nextBtn = document.getElementById('nextStepBtn');
  const submitBtn = document.getElementById('submitFormBtn');

  const percentage = totalSteps > 0 ? Math.round((currentStep / totalSteps) * 100) : 100;

  if (badge) {
    if (currentStep === 0) {
      badge.textContent = `Step 1: Participant Info`;
    } else {
      badge.textContent = `Question ${currentStep} of ${totalSteps}`;
    }
  }

  if (percentText) {
    percentText.textContent = `${percentage}% Completed`;
  }

  if (progressBar) {
    progressBar.style.width = `${percentage}%`;
  }

  if (prevBtn) {
    prevBtn.disabled = (currentStep === 0);
  }

  if (currentStep === totalSteps) {
    if (nextBtn) nextBtn.classList.add('d-none');
    if (submitBtn) submitBtn.classList.remove('d-none');
  } else {
    if (nextBtn) nextBtn.classList.remove('d-none');
    if (submitBtn) submitBtn.classList.add('d-none');
  }
}
