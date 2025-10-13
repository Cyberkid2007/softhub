let statusCheckInterval;

function checkPaymentStatus() {
  // Disable the button temporarily
  const btn = document.querySelector('.refresh-btn');
  const originalText = btn.innerHTML;
  btn.innerHTML = '⏳ Checking...';
  btn.disabled = true;

  // Make AJAX request to check payment status
  fetch('/check_payment_status', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    }
  })
  .then(function(response) { return response.json(); })
  .then(function(data) {
    btn.innerHTML = originalText;
    btn.disabled = false;

    if (data.status === 'paid') {
      // Payment successful - redirect to software
      alert(data.message);
      if (data.redirect) {
        window.location.href = data.redirect;
      }
    } else if (data.status === 'pending') {
      // Still pending - show message
      alert(data.message);
    } else {
      // Error
      alert(data.message);
    }
  })
  .catch(function(error) {
    btn.innerHTML = originalText;
    btn.disabled = false;
    alert('Error checking payment status: ' + error.message);
  });
}

// Auto-check status every 30 seconds if payment is pending
document.addEventListener('DOMContentLoaded', function() {
  const shouldAutoCheck = document.getElementById('auto-check-status');
  if (shouldAutoCheck && shouldAutoCheck.value === 'true') {
    statusCheckInterval = setInterval(function() {
      checkPaymentStatus();
    }, 30000);
  }
});

// Clean up interval when page is unloaded
window.addEventListener('beforeunload', function() {
  if (statusCheckInterval) {
    clearInterval(statusCheckInterval);
  }
});
