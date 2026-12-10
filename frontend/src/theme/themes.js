// The list of available themes. The colours live in tokens.css ([data-theme="<id>"] blocks).
// To add a theme: add a block in tokens.css and one entry here. Nothing else changes.

export const THEMES = [
  { id: 'modern-dark', name: 'Modern Dark', description: 'Graphite surfaces, thin borders, one restrained accent.' },
  { id: 'clean-light', name: 'Clean Light', description: 'Bright and readable, white surfaces, light shadows.' },
  { id: 'midnight', name: 'Midnight', description: 'Near-black, serif headings, quiet sapphire accent.' },
  { id: 'classic', name: 'Classic', description: 'Visible borders, square corners, dense desktop feel.' },
  { id: 'terminal', name: 'Terminal', description: 'Charcoal and amber, monospace for data and status.' },
];

export const DEFAULT_THEME = 'modern-dark';
export const THEME_STORAGE_KEY = 'lf-theme';

export function isValidTheme(id) {
  return THEMES.some((t) => t.id === id);
}
