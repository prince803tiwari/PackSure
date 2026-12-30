/**
 * Generates crisp placeholder SVG data-URI packaging previews for historical
 * demonstration inspections so no external image assets can fail to load.
 */
export function buildSampleLabelSvg({
  title = 'Sample Product',
  subtitle = 'Packaged Commodity',
  netQty = '500 g',
  mrp = '₹245.00',
  accent = '#0f766e',
  missingHint = '',
}) {
  const safeTitle = String(title).replace(/&/g, '&amp;').replace(/</g, '&lt;');
  const safeSubtitle = String(subtitle).replace(/&/g, '&amp;').replace(/</g, '&lt;');
  const safeMissing = String(missingHint).replace(/&/g, '&amp;').replace(/</g, '&lt;');

  const svg = `
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 420" width="640" height="420">
  <rect width="640" height="420" fill="#f1f5f9"/>
  <rect x="130" y="28" width="380" height="364" rx="12" fill="#ffffff" stroke="#cbd5e1" stroke-width="2"/>
  <rect x="130" y="28" width="380" height="72" rx="12" fill="#0f213a"/>
  <rect x="130" y="76" width="380" height="24" fill="#0f213a"/>
  <rect x="130" y="96" width="380" height="6" fill="${accent}"/>
  <text x="320" y="60" font-family="Inter, Arial, sans-serif" font-size="11" font-weight="600" fill="#94a3b8" text-anchor="middle" letter-spacing="1.6">ILLUSTRATIVE PACKAGE PREVIEW</text>
  <text x="320" y="84" font-family="Inter, Arial, sans-serif" font-size="18" font-weight="700" fill="#ffffff" text-anchor="middle">${safeTitle}</text>

  <text x="320" y="132" font-family="Inter, Arial, sans-serif" font-size="12" fill="#64748b" text-anchor="middle">${safeSubtitle}</text>

  <rect x="162" y="152" width="316" height="1" fill="#e2e8f0"/>

  <text x="166" y="182" font-family="Inter, Arial, sans-serif" font-size="11" font-weight="700" fill="#475569">DECLARED LABEL PANEL (DEMO MOCKUP)</text>

  <rect x="166" y="198" width="146" height="58" rx="6" fill="#f8fafc" stroke="#cbd5e1"/>
  <text x="178" y="218" font-family="Inter, Arial, sans-serif" font-size="10" font-weight="600" fill="#64748b">NET QUANTITY</text>
  <text x="178" y="241" font-family="Inter, Arial, sans-serif" font-size="16" font-weight="700" fill="#0f172a">${netQty}</text>

  <rect x="328" y="198" width="146" height="58" rx="6" fill="#f8fafc" stroke="#cbd5e1"/>
  <text x="340" y="218" font-family="Inter, Arial, sans-serif" font-size="10" font-weight="600" fill="#64748b">MRP (INCL. TAXES)</text>
  <text x="340" y="241" font-family="Inter, Arial, sans-serif" font-size="16" font-weight="700" fill="#0f172a">${mrp}</text>

  <rect x="166" y="272" width="308" height="60" rx="6" fill="#f8fafc" stroke="#e2e8f0"/>
  <text x="178" y="294" font-family="Inter, Arial, sans-serif" font-size="10" font-weight="600" fill="#64748b">PACKED BY / CONSUMER CARE PLACEHOLDER</text>
  <text x="178" y="313" font-family="Inter, Arial, sans-serif" font-size="11" fill="#475569">Replace with live camera / package photo upload</text>

  ${
    safeMissing
      ? `<rect x="166" y="344" width="308" height="28" rx="5" fill="#fef2f2" stroke="#fecaca"/>
         <text x="320" y="362" font-family="Inter, Arial, sans-serif" font-size="10.5" font-weight="600" fill="#b91c1c" text-anchor="middle">${safeMissing}</text>`
      : `<rect x="166" y="344" width="308" height="28" rx="5" fill="#f0fdfa" stroke="#99f6e4"/>
         <text x="320" y="362" font-family="Inter, Arial, sans-serif" font-size="10.5" font-weight="600" fill="#0f766e" text-anchor="middle">Sample Demonstration Record — Not Real OCR Output</text>`
  }
</svg>`.trim();

  return `data:image/svg+xml;charset=UTF-8,${encodeURIComponent(svg)}`;
}
