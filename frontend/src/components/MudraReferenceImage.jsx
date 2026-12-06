import { useState } from 'react';
import { getMudraReferenceImage } from '../utils/mudraReferenceImages';

export default function MudraReferenceImage({
  mudra,
  className,
  fallbackClassName,
  children = 'Reference image unavailable.',
}) {
  const referenceImage = getMudraReferenceImage(mudra?.slug)
    || mudra?.reference_image_path
    || null;
  const [failedImage, setFailedImage] = useState(false);

  if (!referenceImage || failedImage === referenceImage) {
    return (
      <div
        className={fallbackClassName}
        role="img"
        aria-label={`${mudra?.name || 'Mudra'} reference image unavailable`}
      >
        {children}
      </div>
    );
  }

  return (
    <img
      className={className}
      src={referenceImage}
      alt={`${mudra?.name || 'Mudra'} reference`}
      onError={() => setFailedImage(referenceImage)}
    />
  );
}
