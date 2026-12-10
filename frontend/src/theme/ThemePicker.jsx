import { THEMES } from './themes.js';
import { useTheme } from './ThemeContext.jsx';

/** A tiny app drawn with the theme's own tokens: navigation, title, card/list row, chip, button, progress. */
export function ThemePreview({ id }) {
  return (
    <div className="lf-preview" data-theme={id} aria-hidden="true">
      <div className="lf-preview-nav">
        <b>Lost &amp; Found</b>
        <span className="on">Browse</span>
        <span>Claims</span>
      </div>
      <div className="lf-preview-body">
        <div className="lf-preview-title">Black backpack</div>
        <div className="lf-preview-muted">Cafeteria · 6 Dec</div>
        <div className="lf-preview-card">
          <span>Student ID card</span>
          <span className="lf-preview-chip">Found</span>
        </div>
        <span className="lf-preview-btn">Claim</span>
        <div className="lf-preview-bar"><i /></div>
      </div>
    </div>
  );
}

/** Radio group of themes. Native radios, so it works with keyboard and screen readers. */
export default function ThemePicker() {
  const { theme, setTheme } = useTheme();
  return (
    <fieldset>
      <legend className="lf-label">Theme</legend>
      <div className="row g-3">
        {THEMES.map((t) => (
          <div className="col-12 col-sm-6 col-lg-4" key={t.id}>
            <label className="lf-theme-option">
              <input type="radio" name="theme" value={t.id} checked={theme === t.id} onChange={() => setTheme(t.id)} />
              <div className="lf-theme-card">
                <ThemePreview id={t.id} />
                <div className="lf-theme-name">
                  <span>{t.name}</span>
                  <span className="lf-theme-tick">✓ Selected</span>
                </div>
                <div className="small text-muted">{t.description}</div>
              </div>
            </label>
          </div>
        ))}
      </div>
    </fieldset>
  );
}
