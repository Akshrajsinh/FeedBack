/**
 * Dynamic Question Builder JavaScript Logic with Auto-Rendering
 */

document.addEventListener('DOMContentLoaded', function() {
  const typeSelect = document.getElementById('new_q_type');
  const optionsWrapper = document.getElementById('optionsInputGroup');
  
  if (typeSelect && optionsWrapper) {
    typeSelect.addEventListener('change', function() {
      const selectedType = this.value;
      if (['multiple_choice', 'checkbox', 'dropdown'].includes(selectedType)) {
        optionsWrapper.style.display = 'block';
      } else {
        optionsWrapper.style.display = 'none';
      }
    });
  }
});

// Dynamic Option Row Adder
function addOptionRow() {
  const container = document.getElementById('optionsListContainer');
  if (!container) return;
  
  const count = container.querySelectorAll('.option-row').length + 1;
  const div = document.createElement('div');
  div.className = 'input-group mb-2 option-row';
  div.innerHTML = `
    <span class="input-group-text"><i class="bi bi-circle"></i></span>
    <input type="text" class="form-control option-input" placeholder="Option Choice ${count}">
    <button class="btn btn-outline-danger" type="button" onclick="this.closest('.option-row').remove()"><i class="bi bi-x"></i></button>
  `;
  container.appendChild(div);
}

// Helper: Format Question Type Title
function formatTypeTitle(typeStr) {
  if (!typeStr) return '';
  return typeStr.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
}

// Helper: Re-index Question Numbers in List & Preview
function reindexQuestions() {
  const cards = document.querySelectorAll('#questionsContainer .question-item-card');
  const previews = document.querySelectorAll('#previewQuestionsList .preview-q-item');
  
  cards.forEach((card, idx) => {
    const numSpan = card.querySelector('.q-index-num');
    if (numSpan) numSpan.textContent = idx + 1;
  });

  previews.forEach((prev, idx) => {
    const numSpan = prev.querySelector('.preview-q-num');
    if (numSpan) numSpan.textContent = idx + 1;
  });

  const countNum = document.getElementById('questionCountNum');
  if (countNum) countNum.textContent = cards.length;

  const emptyNotice = document.getElementById('noQuestionsNotice');
  if (emptyNotice) {
    if (cards.length === 0) emptyNotice.classList.remove('d-none');
    else emptyNotice.classList.add('d-none');
  }
}

// Save Question AJAX with Auto Render
function saveNewQuestion(sessionId) {
  const qTextInput = document.getElementById('new_q_text');
  const qText = qTextInput.value.trim();
  const qType = document.getElementById('new_q_type').value;
  const isRequired = document.getElementById('new_q_required').checked;
  
  if (!qText) {
    showToast('error', 'Please enter question text');
    return;
  }
  
  const options = [];
  if (['multiple_choice', 'checkbox', 'dropdown'].includes(qType)) {
    document.querySelectorAll('.option-input').forEach(input => {
      if (input.value.trim()) {
        options.push(input.value.trim());
      }
    });
  }
  
  fetch('/api/questions/add', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: sessionId,
      question_text: qText,
      question_type: qType,
      is_required: isRequired,
      options: options
    })
  })
  .then(res => res.json())
  .then(data => {
    if (data.success) {
      showToast('success', 'Question added successfully!');
      
      const q = data.question;
      renderNewQuestionDOM(q);
      
      // Reset Modal Form Inputs
      qTextInput.value = '';
      document.querySelectorAll('.option-input').forEach(inp => inp.value = '');
      
      // Close Bootstrap Modal cleanly
      const modalEl = document.getElementById('addQuestionModal');
      if (modalEl) {
        const modalInstance = bootstrap.Modal.getInstance(modalEl) || new bootstrap.Modal(modalEl);
        modalInstance.hide();
      }
    } else {
      showToast('error', data.message || 'Error saving question');
    }
  })
  .catch(err => {
    showToast('error', 'Network error while adding question');
  });
}

// Auto Render DOM Generator for Question Card & Preview Card
function renderNewQuestionDOM(q) {
  const container = document.getElementById('questionsContainer');
  const previewList = document.getElementById('previewQuestionsList');
  if (!container) return;

  const currentCount = container.querySelectorAll('.question-item-card').length;
  const newIndex = currentCount + 1;

  // 1. Create Question Item Card
  const card = document.createElement('div');
  card.className = 'question-item-card';
  card.id = `question-card-${q.id}`;
  card.setAttribute('data-qid', q.id);

  let optionsHtml = '';
  if (q.options && q.options.length > 0) {
    let optsList = q.options.map(opt => `<li><i class="bi bi-circle me-1"></i> ${opt}</li>`).join('');
    optionsHtml = `
      <div class="mt-3 ps-4 ms-2 border-start border-2 border-primary-subtle">
        <span class="extra-small text-muted fw-bold uppercase">Choices:</span>
        <ul class="list-unstyled mb-0 mt-1 extra-small text-secondary">${optsList}</ul>
      </div>
    `;
  }

  card.innerHTML = `
    <div class="d-flex align-items-start justify-content-between gap-2">
      <div class="d-flex align-items-start gap-3">
        <span class="drag-handle mt-1"><i class="bi bi-grip-vertical"></i></span>
        <div>
          <div class="fw-bold text-dark fs-6 q-title-text"><span class="q-index-num">${newIndex}</span>. ${q.question_text}</div>
          <div class="mt-1 d-flex align-items-center gap-2">
            <span class="badge bg-primary-subtle text-primary border border-primary-subtle">${formatTypeTitle(q.question_type)}</span>
            ${q.is_required ? '<span class="badge bg-danger-subtle text-danger">Required</span>' : '<span class="badge bg-light text-muted border">Optional</span>'}
          </div>
        </div>
      </div>
      <div class="d-flex gap-1">
        <button type="button" class="btn btn-sm btn-light border" onclick="moveQuestion(${q.id}, 'up')" title="Move Up"><i class="bi bi-arrow-up"></i></button>
        <button type="button" class="btn btn-sm btn-light border" onclick="moveQuestion(${q.id}, 'down')" title="Move Down"><i class="bi bi-arrow-down"></i></button>
        <button type="button" class="btn btn-sm btn-outline-danger ms-1" onclick="deleteQuestion(${q.id})" title="Delete"><i class="bi bi-trash"></i></button>
      </div>
    </div>
    ${optionsHtml}
  `;

  container.appendChild(card);

  // 2. Create Live Preview Item Card
  if (previewList) {
    const prevCard = document.createElement('div');
    prevCard.className = 'card border-0 shadow-sm p-3 mb-3 preview-q-item';
    prevCard.id = `preview-q-${q.id}`;
    prevCard.setAttribute('data-qid', q.id);

    let inputControl = '<input type="text" class="form-control form-control-sm" placeholder="Answer here...">';
    if (q.question_type === 'rating_star') {
      inputControl = '<div class="text-warning fs-4"><i class="bi bi-star"></i><i class="bi bi-star"></i><i class="bi bi-star"></i><i class="bi bi-star"></i><i class="bi bi-star"></i></div>';
    } else if (q.question_type === 'rating_emoji') {
      inputControl = '<div class="d-flex justify-content-between fs-4"><span>😡</span><span>🙁</span><span>😐</span><span>🙂</span><span>😍</span></div>';
    } else if (q.question_type === 'percentage_slider') {
      inputControl = '<div class="my-1 p-2 bg-white rounded border"><div class="d-flex justify-content-between align-items-center mb-1"><span class="extra-small text-muted">0%</span><span class="badge bg-primary extra-small">50%</span><span class="extra-small text-muted">100%</span></div><input type="range" class="form-range form-range-sm" min="0" max="100" value="50" disabled></div>';
    } else if (q.question_type === 'yes_no') {
      inputControl = '<div class="btn-group btn-group-sm w-100"><button class="btn btn-outline-primary">Yes</button><button class="btn btn-outline-primary">No</button></div>';
    } else if (q.question_type === 'paragraph') {
      inputControl = '<textarea class="form-control form-control-sm" rows="2" placeholder="Write response..."></textarea>';
    }

    prevCard.innerHTML = `
      <label class="form-label fw-semibold extra-small text-dark mb-2 preview-q-label">
        <span class="preview-q-num">${newIndex}</span>. ${q.question_text} ${q.is_required ? '<span class="text-danger">*</span>' : ''}
      </label>
      ${inputControl}
    `;
    previewList.appendChild(prevCard);
  }

  reindexQuestions();
}

// Delete Question AJAX with Auto Render
function deleteQuestion(qId) {
  if (typeof Swal !== 'undefined') {
    Swal.fire({
      title: 'Delete Question?',
      text: 'Are you sure you want to remove this question?',
      icon: 'warning',
      showCancelButton: true,
      confirmButtonColor: '#ef4444',
      confirmButtonText: 'Yes, Delete'
    }).then(res => {
      if (res.isConfirmed) performDelete(qId);
    });
  } else {
    if (confirm('Delete question?')) performDelete(qId);
  }
}

function performDelete(qId) {
  fetch(`/api/questions/${qId}/delete`, { method: 'POST' })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        showToast('info', 'Question deleted');
        
        const card = document.getElementById(`question-card-${qId}`);
        if (card) card.remove();
        
        const previewItem = document.getElementById(`preview-q-${qId}`);
        if (previewItem) previewItem.remove();

        reindexQuestions();
      }
    });
}

// Move Question Up / Down with Auto Render & API reorder call
function moveQuestion(qId, direction) {
  const card = document.getElementById(`question-card-${qId}`);
  const preview = document.getElementById(`preview-q-${qId}`);
  if (!card) return;

  if (direction === 'up' && card.previousElementSibling && !card.previousElementSibling.classList.contains('py-5') && card.previousElementSibling.id !== 'noQuestionsNotice') {
    card.parentNode.insertBefore(card, card.previousElementSibling);
    if (preview && preview.previousElementSibling) {
      preview.parentNode.insertBefore(preview, preview.previousElementSibling);
    }
  } else if (direction === 'down' && card.nextElementSibling) {
    card.parentNode.insertBefore(card.nextElementSibling, card);
    if (preview && preview.nextElementSibling) {
      preview.parentNode.insertBefore(preview.nextElementSibling, preview);
    }
  }

  reindexQuestions();

  // Collect updated order IDs
  const orderList = Array.from(document.querySelectorAll('#questionsContainer .question-item-card'))
    .map(c => parseInt(c.getAttribute('data-qid')))
    .filter(id => !isNaN(id));

  fetch('/api/questions/reorder', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ order: orderList })
  });
}
