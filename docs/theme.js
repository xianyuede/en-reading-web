try {
  document.documentElement.dataset.theme = JSON.parse(localStorage.getItem('enr:settings'))?.theme || 'paper'
} catch {}
