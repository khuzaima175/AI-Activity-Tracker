const accents={violet:'#5E6AD2',blue:'#2878D0',teal:'#128477'};

export function applyAppearance() {
  const preference=localStorage.getItem('agy_theme') || 'system';
  document.documentElement.dataset.theme=preference==='system'?(matchMedia('(prefers-color-scheme: light)').matches?'light':'dark'):preference;
  document.documentElement.style.setProperty('--accent',accents[localStorage.getItem('agy_accent')] || accents.violet);
}

export function initAppearance() {
  applyAppearance();
  matchMedia('(prefers-color-scheme: light)').addEventListener('change',applyAppearance);
}
