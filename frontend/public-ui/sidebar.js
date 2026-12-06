const toggle = document.getElementById('sidebar-toggle');
const content = document.getElementById('sidebar-content');
const menu = document.getElementById('sidebar-menu');
const settings = document.getElementById('sidebar-settings');
const openSettings = document.getElementById('settings-open');
const back = document.getElementById('settings-back');
const narrow = matchMedia('(max-width: 680px)');
let choice;

try {
  const saved = sessionStorage.getItem('bioverse-sidebar');
  if (saved === 'open' || saved === 'closed') choice = saved === 'open';
} catch {
  // The sidebar remains usable without browser storage.
}

function renderSidebar() {
  const expanded = choice ?? !narrow.matches;
  document.body.classList.toggle('sidebar-collapsed', !expanded);
  content.hidden = !expanded;
  toggle.setAttribute('aria-expanded', String(expanded));
  toggle.setAttribute('aria-label', expanded ? 'Collapse sidebar' : 'Expand sidebar');
  toggle.title = toggle.getAttribute('aria-label');
}

toggle.addEventListener('click', () => {
  choice = content.hidden;
  try {
    sessionStorage.setItem('bioverse-sidebar', choice ? 'open' : 'closed');
  } catch {
    // Keep the current choice for this page.
  }
  renderSidebar();
});
narrow.addEventListener('change', renderSidebar);
renderSidebar();

openSettings.addEventListener('click', () => {
  openSettings.setAttribute('aria-expanded', 'true');
  menu.hidden = true;
  settings.hidden = false;
  back.focus();
});
back.addEventListener('click', () => {
  settings.hidden = true;
  menu.hidden = false;
  openSettings.setAttribute('aria-expanded', 'false');
  openSettings.focus();
});

for (const input of settings.querySelectorAll('input')) {
  input.checked = input.value === document.documentElement.dataset[input.name];
  input.addEventListener('change', () => {
    document.documentElement.dataset[input.name] = input.value;
    try {
      localStorage.setItem('bioverse-' + input.name, input.value);
    } catch {
      // The setting still works for this page.
    }
  });
}
