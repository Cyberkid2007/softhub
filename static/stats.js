document.addEventListener('DOMContentLoaded', function() {
  // Fetch real statistics from the API
  fetchStats();

  async function fetchStats() {
    try {
      const response = await fetch('/api/stats');
      const stats = await response.json();

      if (response.ok) {
        // Update the data attributes with real values
        updateStatTargets(stats);

        // Start animations after data is loaded
        animateStats();
      } else {
        console.error('Failed to fetch stats:', stats.error);
        // Fallback to default values
        animateStats();
      }
    } catch (error) {
      console.error('Error fetching stats:', error);
      // Fallback to default values
      animateStats();
    }
  }

  function updateStatTargets(stats) {
    const statElements = document.querySelectorAll('.stat-number');

    // Map stats to elements (assuming order: users, software, developers, downloads)
    const statMapping = [
      { key: 'active_users', element: statElements[0] },
      { key: 'software_titles', element: statElements[1] },
      { key: 'developers', element: statElements[2] },
      { key: 'total_downloads', element: statElements[3] }
    ];

    statMapping.forEach(({ key, element }) => {
      if (element && stats[key] !== undefined) {
        element.setAttribute('data-target', stats[key]);
      }
    });
  }

  function animateStats() {
    // Animate statistics when they come into view
    const statNumbers = document.querySelectorAll('.stat-number');
    const observerOptions = {
      threshold: 0.5,
      rootMargin: '0px 0px -100px 0px'
    };

    const observer = new IntersectionObserver(function(entries) {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          const target = entry.target;
          const targetNumber = parseInt(target.getAttribute('data-target') || 0);
          animateNumber(target, 0, targetNumber, 2000);
          observer.unobserve(target);
        }
      });
    }, observerOptions);

    statNumbers.forEach(stat => {
      observer.observe(stat);
    });
  }

  function animateNumber(element, start, end, duration) {
    const startTime = performance.now();

    function update(currentTime) {
      const elapsed = currentTime - startTime;
      const progress = Math.min(elapsed / duration, 1);

      // Easing function for smooth animation
      const easeOut = 1 - Math.pow(1 - progress, 3);
      const current = Math.floor(start + (end - start) * easeOut);

      element.textContent = current.toLocaleString();

      if (progress < 1) {
        requestAnimationFrame(update);
      } else {
        element.textContent = end.toLocaleString();
      }
    }

    requestAnimationFrame(update);
  }

  // Add scroll animations for sections
  const sections = document.querySelectorAll('section');
  const sectionObserver = new IntersectionObserver(function(entries) {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.style.opacity = '1';
        entry.target.style.transform = 'translateY(0)';
      }
    });
  }, { threshold: 0.1 });

  sections.forEach(section => {
    section.style.opacity = '0';
    section.style.transform = 'translateY(30px)';
    section.style.transition = 'opacity 0.6s ease, transform 0.6s ease';
    sectionObserver.observe(section);
  });
});
