document.addEventListener('DOMContentLoaded', () => {
  const text = "Welcome to SoftHub";
  const typingElement = document.getElementById('typing-text');
  let index = 0;

  function type() {
    if (index < text.length) {
      typingElement.textContent += text.charAt(index);
      index++;
      setTimeout(type, 150);
    }
  }

  typingElement.textContent = '';
  type();
});
