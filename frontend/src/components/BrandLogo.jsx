import React from 'react';
import { Link } from 'react-router-dom';

export default function BrandLogo({ to = '/', className = 'brand-mark', imageClassName = '' }) {
  return (
    <Link to={to} className={className} aria-label="HireMatch AI home">
      <img
        className={`brand-logo-image ${imageClassName}`.trim()}
        src="/hirematch-ai-logo.png"
        alt="HireMatch AI"
      />
    </Link>
  );
}
