export const ALLOWED_IMAGE_TYPES = ['image/jpeg', 'image/jpg', 'image/png'];
export const ALLOWED_EXTENSIONS = ['.jpg', '.jpeg', '.png'];
export const MAX_FILE_SIZE_MB = 8;
export const MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024;
export const MAX_IMAGE_COUNT = 5;

/**
 * Validates uploaded product package image files for type and size.
 * Returns { validFiles, errors }.
 */
export function validateImageFiles(fileList, existingCount = 0) {
  const files = Array.from(fileList || []);
  const validFiles = [];
  const errors = [];

  if (existingCount + files.length > MAX_IMAGE_COUNT) {
    errors.push(
      `You can upload up to ${MAX_IMAGE_COUNT} images per inspection. Extra files were skipped.`
    );
  }

  const remainingSlots = Math.max(0, MAX_IMAGE_COUNT - existingCount);

  files.slice(0, remainingSlots).forEach((file) => {
    const lowerName = file.name.toLowerCase();
    const hasValidExtension = ALLOWED_EXTENSIONS.some((ext) =>
      lowerName.endsWith(ext)
    );
    const hasValidMime = ALLOWED_IMAGE_TYPES.includes(file.type);

    if (!hasValidMime && !hasValidExtension) {
      errors.push(
        `"${file.name}" is not supported. Please upload JPG, JPEG, or PNG images only.`
      );
      return;
    }

    if (file.size === 0) {
      errors.push(`"${file.name}" appears to be empty.`);
      return;
    }

    if (file.size > MAX_FILE_SIZE_BYTES) {
      errors.push(
        `"${file.name}" exceeds the ${MAX_FILE_SIZE_MB} MB limit.`
      );
      return;
    }

    validFiles.push(file);
  });

  return { validFiles, errors };
}

/**
 * Validates New Inspection metadata form fields.
 */
export function validateInspectionForm({ productName, category, manufacturer, images }) {
  const errors = {};

  if (!images || images.length === 0) {
    errors.images = 'Please upload at least one packaged product image (JPG, JPEG, or PNG).';
  }

  if (!productName || !productName.trim()) {
    errors.productName = 'Product name is required.';
  } else if (productName.trim().length < 3) {
    errors.productName = 'Product name must be at least 3 characters.';
  }

  if (!category || !category.trim()) {
    errors.category = 'Please select a product category.';
  }

  if (!manufacturer || !manufacturer.trim()) {
    errors.manufacturer = 'Manufacturer or packer name is required.';
  }

  return errors;
}
