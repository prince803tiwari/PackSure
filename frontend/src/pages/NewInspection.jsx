import React, { useState } from 'react';
import { useNavigate, useOutletContext } from 'react-router-dom';
import {
  ScanLine,
  AlertCircle,
  CheckCircle2,
  RotateCcw,
  ShieldAlert,
} from 'lucide-react';
import PageHeader from '../components/PageHeader';
import ImageUploader from '../components/ImageUploader';
import { PRODUCT_CATEGORIES } from '../data/dummyData';
import { validateInspectionForm } from '../utils/validators';
import { uploadInspectionImage, startInspection } from '../services/api';

const INITIAL_FORM = {
  productName: '',
  category: '',
  manufacturer: '',
  description: '',
};

export default function NewInspection() {
  const navigate = useNavigate();
  const { showToast } = useOutletContext() || {};

  const [images, setImages] = useState([]);
  const [form, setForm] = useState(INITIAL_FORM);
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState('');

  function handleFieldChange(field, value) {
    setForm((prev) => ({ ...prev, [field]: value }));
    if (errors[field]) {
      setErrors((prev) => ({ ...prev, [field]: undefined }));
    }
  }

  function handleImagesChange(nextImages) {
    setImages(nextImages);
    if (nextImages.length > 0 && errors.images) {
      setErrors((prev) => ({ ...prev, images: undefined }));
    }
  }

  function handleReset() {
    images.forEach((img) => {
      if (img.previewUrl) URL.revokeObjectURL(img.previewUrl);
    });
    setImages([]);
    setForm(INITIAL_FORM);
    setErrors({});
    setSubmitError('');
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setSubmitError('');

    const validationErrors = validateInspectionForm({
      ...form,
      images,
    });
    setErrors(validationErrors);

    if (Object.keys(validationErrors).length > 0) {
      showToast?.('Please complete all required fields and upload an image.', 'error');
      return;
    }

    try {
      setSubmitting(true);

      // 1. Placeholder upload call (routes to Python API when VITE_USE_MOCK_API=false)
      const uploadResponse = await uploadInspectionImage(
        images.map((item) => item.file),
        form
      );

      // 2. Placeholder start inspection call
      const previewUrls = images.map((item) => item.previewUrl);
      const startResponse = await startInspection({
        uploadId: uploadResponse.uploadId,
        metadata: form,
        previewUrls,
      });

      // Navigate to the visual placeholder Processing screen, then onwards to Results
      navigate(`/inspection/${encodeURIComponent(startResponse.inspectionId)}/processing`, {
        state: {
          inspectionId: startResponse.inspectionId,
          productName: form.productName.trim(),
          imageCount: images.length,
          previewUrl: previewUrls[0] || null,
          isDemo: startResponse.isDemo,
        },
      });
    } catch (err) {
      setSubmitError(err.message || 'Unable to start inspection. Please try again.');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div>
      <PageHeader
        title="New Inspection"
        description="Upload packaged product images and supply basic metadata to initiate a compliance inspection workflow."
        breadcrumbs={[
          { label: 'Dashboard', to: '/dashboard' },
          { label: 'New Inspection' },
        ]}
        showDemoTag
        demoTagLabel="Simulated Pipeline"
      />

      <div className="demo-banner" role="note">
        <AlertCircle size={17} />
        <div>
          <strong>No Real OCR Executed Here:</strong> Clicking{' '}
          <strong>Start Inspection</strong> calls placeholder functions in{' '}
          <code>src/services/api.js</code>, shows a simulated 5-stage processing screen,
          and opens a clearly labelled demonstration results page. Your OpenCV +
          PaddleOCR backend will plug directly into these functions later.
        </div>
      </div>

      <form onSubmit={handleSubmit} noValidate>
        <div className="grid-1-1-5" style={{ alignItems: 'start' }}>
          {/* Left: Product Image Upload */}
          <section className="card">
            <div className="card-header">
              <div className="card-title-group">
                <h2 className="card-title">1. Product Packaging Images</h2>
                <span className="card-subtitle">
                  Upload front, rear, and MRP declaration panels
                </span>
              </div>
              {images.length > 0 && (
                <span className="badge badge-info">
                  {images.length} selected
                </span>
              )}
            </div>
            <div className="card-body">
              <ImageUploader
                images={images}
                onChange={handleImagesChange}
                externalError={errors.images}
              />
            </div>
          </section>

          {/* Right: Metadata Form */}
          <section className="card">
            <div className="card-header">
              <div className="card-title-group">
                <h2 className="card-title">2. Product Information</h2>
                <span className="card-subtitle">
                  Basic identification details submitted alongside the images
                </span>
              </div>
            </div>
            <div className="card-body">
              <div className="form-grid">
                <div className="form-group full-width">
                  <label htmlFor="productName" className="form-label">
                    Product Name <span className="form-required">*</span>
                  </label>
                  <input
                    id="productName"
                    type="text"
                    className={`form-input ${errors.productName ? 'is-error' : ''}`}
                    placeholder="e.g., Sunrise Roasted Oats 500g"
                    value={form.productName}
                    onChange={(e) => handleFieldChange('productName', e.target.value)}
                    disabled={submitting}
                  />
                  {errors.productName && (
                    <span className="form-error">
                      <ShieldAlert size={13} />
                      {errors.productName}
                    </span>
                  )}
                </div>

                <div className="form-group">
                  <label htmlFor="category" className="form-label">
                    Product Category <span className="form-required">*</span>
                  </label>
                  <select
                    id="category"
                    className={`form-select ${errors.category ? 'is-error' : ''}`}
                    value={form.category}
                    onChange={(e) => handleFieldChange('category', e.target.value)}
                    disabled={submitting}
                  >
                    <option value="">Select category…</option>
                    {PRODUCT_CATEGORIES.map((cat) => (
                      <option key={cat} value={cat}>
                        {cat}
                      </option>
                    ))}
                  </select>
                  {errors.category && (
                    <span className="form-error">
                      <ShieldAlert size={13} />
                      {errors.category}
                    </span>
                  )}
                </div>

                <div className="form-group">
                  <label htmlFor="manufacturer" className="form-label">
                    Manufacturer / Packer Name <span className="form-required">*</span>
                  </label>
                  <input
                    id="manufacturer"
                    type="text"
                    className={`form-input ${errors.manufacturer ? 'is-error' : ''}`}
                    placeholder="e.g., Sunrise Foods Pvt. Ltd."
                    value={form.manufacturer}
                    onChange={(e) => handleFieldChange('manufacturer', e.target.value)}
                    disabled={submitting}
                  />
                  {errors.manufacturer && (
                    <span className="form-error">
                      <ShieldAlert size={13} />
                      {errors.manufacturer}
                    </span>
                  )}
                </div>

                <div className="form-group full-width">
                  <label htmlFor="description" className="form-label">
                    Optional Product Description / Notes
                  </label>
                  <textarea
                    id="description"
                    className="form-textarea"
                    placeholder="Packaging type (pouch, bottle, carton), capture angle notes, or inspector observations…"
                    value={form.description}
                    onChange={(e) => handleFieldChange('description', e.target.value)}
                    disabled={submitting}
                  />
                  <span className="form-hint">
                    Optional notes will be stored alongside the inspection request payload.
                  </span>
                </div>
              </div>

              {submitError && (
                <div className="upload-error-list" role="alert">
                  <div className="upload-error-item">
                    <AlertCircle size={14} style={{ flexShrink: 0, marginTop: '1px' }} />
                    <span>{submitError}</span>
                  </div>
                </div>
              )}
            </div>

            <div
              className="card-footer"
              style={{
                display: 'flex',
                flexWrap: 'wrap',
                justifyContent: 'space-between',
                alignItems: 'center',
                gap: '12px',
              }}
            >
              <button
                type="button"
                className="btn btn-secondary"
                onClick={handleReset}
                disabled={submitting}
              >
                <RotateCcw size={15} />
                <span>Reset Form</span>
              </button>

              <button
                type="submit"
                className="btn btn-accent btn-lg"
                disabled={submitting}
              >
                <ScanLine size={17} />
                <span>{submitting ? 'Preparing Pipeline…' : 'Start Inspection'}</span>
              </button>
            </div>
          </section>
        </div>
      </form>

      {/* Capture Guidelines Card */}
      <section className="card">
        <div className="card-header">
          <div className="card-title-group">
            <h2 className="card-title">Image Capture Guidelines (for Future OCR Engine)</h2>
            <span className="card-subtitle">
              Recommended photo quality when OpenCV + PaddleOCR backend is connected
            </span>
          </div>
        </div>
        <div className="card-body">
          <ul
            className="checklist"
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))',
              gap: '12px',
            }}
          >
            <li className="checklist-item">
              <CheckCircle2 size={16} />
              <span>Keep the package flat and centered with minimal tilt or glare.</span>
            </li>
            <li className="checklist-item">
              <CheckCircle2 size={16} />
              <span>Include clear shots of both Principal Display Panel and rear label.</span>
            </li>
            <li className="checklist-item">
              <CheckCircle2 size={16} />
              <span>Ensure MRP, net quantity, and consumer care text are in sharp focus.</span>
            </li>
            <li className="checklist-item">
              <CheckCircle2 size={16} />
              <span>Use even lighting to prevent shadows across small date/batch stamps.</span>
            </li>
          </ul>
        </div>
      </section>
    </div>
  );
}
