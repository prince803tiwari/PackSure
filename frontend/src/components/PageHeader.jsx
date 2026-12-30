import React from 'react';
import { Link } from 'react-router-dom';
import { ChevronRight } from 'lucide-react';
import { DemoDataTag } from './StatusBadge';

export default function PageHeader({
  title,
  description,
  breadcrumbs = [],
  actions = null,
  showDemoTag = false,
  demoTagLabel = 'Demonstration Data',
}) {
  return (
    <header className="page-header">
      <div className="page-header-left">
        {breadcrumbs.length > 0 && (
          <nav className="breadcrumbs" aria-label="Breadcrumb">
            {breadcrumbs.map((crumb, idx) => {
              const isLast = idx === breadcrumbs.length - 1;
              return (
                <React.Fragment key={crumb.label}>
                  {idx > 0 && <ChevronRight size={13} aria-hidden="true" />}
                  {crumb.to && !isLast ? (
                    <Link to={crumb.to}>{crumb.label}</Link>
                  ) : (
                    <span aria-current={isLast ? 'page' : undefined}>
                      {crumb.label}
                    </span>
                  )}
                </React.Fragment>
              );
            })}
          </nav>
        )}

        <div className="page-title-row">
          <h1 className="page-title">{title}</h1>
          {showDemoTag && <DemoDataTag label={demoTagLabel} />}
        </div>

        {description && <p className="page-description">{description}</p>}
      </div>

      {actions && <div className="page-header-actions">{actions}</div>}
    </header>
  );
}
