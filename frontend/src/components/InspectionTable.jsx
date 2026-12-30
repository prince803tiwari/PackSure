import React from 'react';
import { Link } from 'react-router-dom';
import { Eye, FileSearch } from 'lucide-react';
import StatusBadge from './StatusBadge';
import { formatDate } from '../utils/formatters';

export default function InspectionTable({
  inspections = [],
  emptyTitle = 'No inspections found',
  emptyDescription = 'Try adjusting your search or filter criteria.',
  dateHeader = 'Inspection Date',
  reviewerHeader = 'Reviewer',
}) {
  if (!inspections.length) {
    return (
      <div className="empty-state">
        <div className="empty-state-icon" aria-hidden="true">
          <FileSearch size={22} />
        </div>
        <div className="empty-state-title">{emptyTitle}</div>
        <p className="empty-state-desc">{emptyDescription}</p>
      </div>
    );
  }

  return (
    <div className="table-responsive">
      <table className="data-table">
        <thead>
          <tr>
            <th>Inspection ID</th>
            <th>Product Name</th>
            <th>{dateHeader}</th>
            <th>Status</th>
            <th>{reviewerHeader}</th>
            <th style={{ textAlign: 'right' }}>Action</th>
          </tr>
        </thead>
        <tbody>
          {inspections.map((item) => (
            <tr key={item.id}>
              <td>
                <span className="table-id">{item.id}</span>
              </td>
              <td>
                <div className="table-product-cell">
                  <span className="table-product-name">{item.productName}</span>
                  <span className="table-product-sub">{item.category}</span>
                </div>
              </td>
              <td>{formatDate(item.date)}</td>
              <td>
                <StatusBadge status={item.status} />
              </td>
              <td>{item.reviewer || 'Unassigned'}</td>
              <td style={{ textAlign: 'right' }}>
                <Link
                  to={`/inspection/${encodeURIComponent(item.id)}/results`}
                  className="btn btn-secondary btn-sm"
                >
                  <Eye size={14} />
                  <span>View Details</span>
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
