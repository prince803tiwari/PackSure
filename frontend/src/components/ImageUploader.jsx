import React, { useRef, useState } from 'react';
import { UploadCloud, X, AlertTriangle, ImagePlus } from 'lucide-react';
import {
  validateImageFiles,
  MAX_FILE_SIZE_MB,
  MAX_IMAGE_COUNT,
} from '../utils/validators';
import { formatFileSize } from '../utils/formatters';

export default function ImageUploader({
  images,
  onChange,
  externalError = '',
}) {
  const inputRef = useRef(null);
  const [isDragging, setIsDragging] = useState(false);
  const [fileErrors, setFileErrors] = useState([]);

  function processFiles(fileList) {
    const { validFiles, errors } = validateImageFiles(fileList, images.length);
    setFileErrors(errors);

    if (validFiles.length > 0) {
      const mapped = validFiles.map((file) => ({
        id: `${file.name}-${file.lastModified}-${Math.random().toString(36).slice(2, 8)}`,
        file,
        name: file.name,
        size: file.size,
        previewUrl: URL.createObjectURL(file),
      }));
      onChange([...images, ...mapped]);
    }
  }

  function handleInputChange(event) {
    processFiles(event.target.files);
    // Reset input so re-selecting the same file after removing still triggers onChange
    event.target.value = '';
  }

  function handleDragOver(event) {
    event.preventDefault();
    event.stopPropagation();
    if (!isDragging) setIsDragging(true);
  }

  function handleDragLeave(event) {
    event.preventDefault();
    event.stopPropagation();
    setIsDragging(false);
  }

  function handleDrop(event) {
    event.preventDefault();
    event.stopPropagation();
    setIsDragging(false);
    processFiles(event.dataTransfer.files);
  }

  function handleRemove(imageId) {
    const target = images.find((img) => img.id === imageId);
    if (target?.previewUrl) {
      URL.revokeObjectURL(target.previewUrl);
    }
    onChange(images.filter((img) => img.id !== imageId));
    setFileErrors([]);
  }

  const hasError = Boolean(externalError) || fileErrors.length > 0;

  return (
    <div>
      <div
        className={`dropzone ${isDragging ? 'is-dragging' : ''} ${
          hasError && images.length === 0 ? 'is-error' : ''
        }`}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
        role="button"
        tabIndex={0}
        aria-label="Upload product packaging images"
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            inputRef.current?.click();
          }
        }}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".jpg,.jpeg,.png,image/jpeg,image/png"
          multiple
          onChange={handleInputChange}
          className="sr-only"
          aria-hidden="true"
          tabIndex={-1}
        />

        <div className="dropzone-icon" aria-hidden="true">
          <UploadCloud size={24} />
        </div>
        <div className="dropzone-title">
          Drag and drop packaging images here
        </div>
        <div className="dropzone-sub">
          or click to browse files from your computer
        </div>

        <div style={{ marginTop: '14px' }}>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={(e) => {
              e.stopPropagation();
              inputRef.current?.click();
            }}
          >
            <ImagePlus size={14} />
            <span>Browse Files</span>
          </button>
        </div>

        <div className="dropzone-specs">
          Supported formats: JPG, JPEG, PNG · Max {MAX_FILE_SIZE_MB} MB per image · Up to{' '}
          {MAX_IMAGE_COUNT} images (front, back, MRP panel)
        </div>
      </div>

      {externalError && images.length === 0 && (
        <div className="upload-error-list" role="alert">
          <div className="upload-error-item">
            <AlertTriangle size={14} style={{ flexShrink: 0, marginTop: '1px' }} />
            <span>{externalError}</span>
          </div>
        </div>
      )}

      {fileErrors.length > 0 && (
        <div className="upload-error-list" role="alert">
          {fileErrors.map((err, idx) => (
            <div key={idx} className="upload-error-item">
              <AlertTriangle size={14} style={{ flexShrink: 0, marginTop: '1px' }} />
              <span>{err}</span>
            </div>
          ))}
        </div>
      )}

      {images.length > 0 && (
        <div className="preview-grid" aria-label="Uploaded image previews">
          {images.map((img, idx) => (
            <div key={img.id} className="preview-card">
              <div className="preview-thumb-wrap">
                <img
                  src={img.previewUrl}
                  alt={`Uploaded product preview ${img.name}`}
                  className="preview-thumb"
                />
                {idx === 0 && (
                  <span className="preview-primary-pill">Primary</span>
                )}
                <button
                  type="button"
                  className="preview-remove-btn"
                  onClick={() => handleRemove(img.id)}
                  aria-label={`Remove ${img.name}`}
                  title="Remove image"
                >
                  <X size={13} />
                </button>
              </div>
              <div className="preview-meta">
                <span className="preview-name" title={img.name}>
                  {img.name}
                </span>
                <span className="preview-size">{formatFileSize(img.size)}</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
