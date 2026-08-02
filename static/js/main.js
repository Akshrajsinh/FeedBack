/**
 * Smart QR-Based Live Feedback System - Main JS
 */

document.addEventListener('DOMContentLoaded', function() {
  // Mobile & Tablet Sidebar Toggle with Backdrop
  const sidebarToggleBtn = document.getElementById('sidebarToggleBtn');
  const sidebar = document.getElementById('sidebar');
  let backdrop = document.querySelector('.sidebar-backdrop');

  if (sidebarToggleBtn && sidebar) {
    if (!backdrop) {
      backdrop = document.createElement('div');
      backdrop.className = 'sidebar-backdrop';
      document.body.appendChild(backdrop);
    }

    function toggleSidebar() {
      sidebar.classList.toggle('show');
      backdrop.classList.toggle('show');
    }

    sidebarToggleBtn.addEventListener('click', toggleSidebar);
    backdrop.addEventListener('click', toggleSidebar);

    // Auto-close sidebar on mobile when navigating
    document.querySelectorAll('.sidebar .nav-link-custom').forEach(link => {
      link.addEventListener('click', () => {
        if (window.innerWidth < 992) {
          sidebar.classList.remove('show');
          backdrop.classList.remove('show');
        }
      });
    });
  }

  // Initialize DataTables if present
  if (window.jQuery && $.fn.DataTable) {
    $('.datatable-custom').DataTable({
      responsive: true,
      pageLength: 10,
      lengthMenu: [5, 10, 25, 50, 100],
      language: {
        search: "_INPUT_",
        searchPlaceholder: "Search records..."
      },
      dom: '<"row mb-3"<"col-md-6"l><"col-md-6"f>>rt<"row mt-3"<"col-md-6"i><"col-md-6"p>>'
    });
  }

  // Initialize Bootstrap Tooltips
  var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
  tooltipTriggerList.map(function (tooltipTriggerEl) {
    return new bootstrap.Tooltip(tooltipTriggerEl);
  });
});

/**
 * Toast Notification Helper using SweetAlert2
 */
function showToast(icon, title) {
  if (typeof Swal !== 'undefined') {
    Swal.fire({
      icon: icon,
      title: title,
      toast: true,
      position: 'top-end',
      showConfirmButton: false,
      timer: 3500,
      timerProgressBar: true
    });
  } else {
    alert(title);
  }
}

/**
 * Delete Confirmation Helper using SweetAlert2
 */
function confirmDelete(formId, itemName = 'item') {
  if (typeof Swal !== 'undefined') {
    Swal.fire({
      title: 'Are you sure?',
      text: `Do you really want to delete this ${itemName}? This action cannot be undone.`,
      icon: 'warning',
      showCancelButton: true,
      confirmButtonColor: '#ef4444',
      cancelButtonColor: '#64748b',
      confirmButtonText: 'Yes, delete it!'
    }).then((result) => {
      if (result.isConfirmed) {
        document.getElementById(formId).submit();
      }
    });
  } else {
    if (confirm(`Do you really want to delete this ${itemName}?`)) {
      document.getElementById(formId).submit();
    }
  }
}

/**
 * Copy Text / Session Link to Clipboard
 */
function copyToClipboard(text) {
  navigator.clipboard.writeText(text).then(() => {
    showToast('success', 'Link copied to clipboard!');
  }).catch(err => {
    showToast('error', 'Failed to copy link.');
  });
}
