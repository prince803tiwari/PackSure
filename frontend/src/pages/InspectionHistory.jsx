import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { Search, Plus, RotateCcw, ChevronLeft, ChevronRight, AlertCircle } from 'lucide-react';
import PageHeader from '../components/PageHeader';
import InspectionTable from '../components/InspectionTable';
import { getInspectionHistory } from '../services/api';

const PAGE_SIZE = 5;
const STATUS_OPTIONS = ['All', 'Compliant', 'Potential Violation', 'Pending Review'];

export default function InspectionHistory() {
  const [inspections, setInspections] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('All');
  const [dateFilter, setDateFilter] = useState('');
  const [currentPage, setCurrentPage] = useState(1);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        setLoading(true);
        const rows = await getInspectionHistory();
        if (active) setInspections(rows);
      } catch (err) {
        if (active) setError(err.message || 'Unable to load inspection history.');
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return inspections.filter((item) => {
      const matchesSearch =
        !q ||
        item.id.toLowerCase().includes(q) ||
        item.productName.toLowerCase().includes(q) ||
        (item.manufacturer || '').toLowerCase().includes(q) ||
        (item.reviewer || '').toLowerCase().includes(q);
      const matchesStatus = statusFilter === 'All' || item.status === statusFilter;
      const matchesDate = !dateFilter || item.date === dateFilter;
      return matchesSearch && matchesStatus && matchesDate;
    });
  }, [inspections, search, statusFilter, dateFilter]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const safePage = Math.min(currentPage, totalPages);
  const paginatedRows = filtered.slice(
    (safePage - 1) * PAGE_SIZE,
    safePage * PAGE_SIZE
  );

  function resetFilters() {
    setSearch('');
    setStatusFilter('All');
    setDateFilter('');
    setCurrentPage(1);
  }

  const hasActiveFilters = Boolean(search || statusFilter !== 'All' || dateFilter);

  return (
    <div>
      <PageHeader
        title="Inspection History"
        description="Browse, search, and filter completed and pending product label inspections."
        breadcrumbs={[
          { label: 'Dashboard', to: '/dashboard' },
          { label: 'Inspection History' },
        ]}
        showDemoTag
        demoTagLabel="Sample Records"
        actions={
          <Link to="/inspection/new" className="btn btn-accent">
            <Plus size={16} />
            <span>New Inspection</span>
          </Link>
        }
      />

      <div className="demo-banner" role="note">
        <AlertCircle size={17} />
        <div>
          <strong>Demonstration Archive:</strong> Displaying sample entries from{' '}
          <code>src/data/dummyData.js</code> plus any demo inspections submitted during
          this browser session.
        </div>
      </div>

      <section className="card">
        {/* Search & Filters */}
        <div className="filter-bar">
          <div className="search-input-wrap">
            <Search size={15} aria-hidden="true" />
            <input
              type="search"
              className="form-input search-input"
              placeholder="Search by ID, product name, manufacturer, or inspector…"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setCurrentPage(1);
              }}
              aria-label="Search inspections"
            />
          </div>

          <select
            className="form-select filter-select"
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setCurrentPage(1);
            }}
            aria-label="Filter by status"
          >
            {STATUS_OPTIONS.map((opt) => (
              <option key={opt} value={opt}>
                {opt === 'All' ? 'All Statuses' : opt}
              </option>
            ))}
          </select>

          <input
            type="date"
            className="form-input filter-date"
            value={dateFilter}
            onChange={(e) => {
              setDateFilter(e.target.value);
              setCurrentPage(1);
            }}
            aria-label="Filter by inspection date"
          />

          {hasActiveFilters && (
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={resetFilters}
            >
              <RotateCcw size={14} />
              <span>Clear</span>
            </button>
          )}
        </div>

        {/* Table */}
        {error ? (
          <div className="card-body">
            <div className="upload-error-item">{error}</div>
          </div>
        ) : loading ? (
          <div className="loading-panel">
            <div className="spinner" />
            <span>Loading inspection records…</span>
          </div>
        ) : (
          <InspectionTable
            inspections={paginatedRows}
            dateHeader="Date"
            reviewerHeader="Inspector"
            emptyTitle="No matching inspections"
            emptyDescription="No demonstration records match your active search, status, or date filters."
          />
        )}

        {/* Pagination */}
        {!loading && !error && filtered.length > 0 && (
          <div className="pagination-bar">
            <span>
              Showing{' '}
              <strong>
                {(safePage - 1) * PAGE_SIZE + 1}–
                {Math.min(safePage * PAGE_SIZE, filtered.length)}
              </strong>{' '}
              of <strong>{filtered.length}</strong> sample records
            </span>

            <div className="pagination-controls" role="navigation" aria-label="Pagination">
              <button
                type="button"
                className="page-btn"
                onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                disabled={safePage === 1}
                aria-label="Previous page"
              >
                <ChevronLeft size={15} />
              </button>

              {Array.from({ length: totalPages }, (_, i) => i + 1).map((pageNum) => (
                <button
                  key={pageNum}
                  type="button"
                  className={`page-btn ${pageNum === safePage ? 'active' : ''}`}
                  onClick={() => setCurrentPage(pageNum)}
                  aria-current={pageNum === safePage ? 'page' : undefined}
                >
                  {pageNum}
                </button>
              ))}

              <button
                type="button"
                className="page-btn"
                onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                disabled={safePage === totalPages}
                aria-label="Next page"
              >
                <ChevronRight size={15} />
              </button>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
