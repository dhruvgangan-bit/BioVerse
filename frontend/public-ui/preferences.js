for (const [key, options] of Object.entries({
  theme: ['dark', 'light', 'system'],
  size: ['small', 'normal', 'large'],
})) {
  try {
    const value = localStorage.getItem('bioverse-' + key);
    if (options.includes(value)) document.documentElement.dataset[key] = value;
  } catch {
    // Defaults remain available when storage is blocked.
  }
}
