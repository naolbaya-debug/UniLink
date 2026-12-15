import { useEffect, useRef, useState } from 'react';

const MAX_PHOTO_BYTES = 8 * 1024 * 1024;
const ALLOWED_TYPES = new Set(['image/jpeg', 'image/png', 'image/webp']);

function photoError(file) {
  if (!file) return 'Choose a photo to continue.';
  const type = (file.type || '').toLowerCase();
  const name = (file.name || '').toLowerCase();
  const extensionOk = /\.(jpe?g|png|webp)$/.test(name);
  if ((type && !ALLOWED_TYPES.has(type)) || (!type && !extensionOk)) {
    return 'Use a JPG, PNG, or WebP photo. Phone formats such as HEIC are not accepted.';
  }
  if (file.size > MAX_PHOTO_BYTES) {
    return 'That photo is larger than 8 MB. Choose a smaller one.';
  }
  return '';
}

/**
 * Profile or match photo picker.
 * Gallery opens the device file chooser. Camera starts only after the user asks for it.
 */
export function PhotoPicker({
  title,
  description,
  savedText,
  hasPhoto,
  savedPhotoUrl = '',
  photoFile,
  onSelect,
  cameraOnly = false,
  updateMode = false,
}) {
  const [previewUrl, setPreviewUrl] = useState('');
  const [mode, setMode] = useState('idle');
  const [cameraReady, setCameraReady] = useState(false);
  const [error, setError] = useState('');
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const galleryInputRef = useRef(null);
  const cameraRequestRef = useRef(0);

  useEffect(() => {
    if (!photoFile) {
      setPreviewUrl('');
      return undefined;
    }
    const url = URL.createObjectURL(photoFile);
    setPreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [photoFile]);

  useEffect(() => () => {
    cameraRequestRef.current += 1;
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
  }, []);

  function assignVideo(node) {
    videoRef.current = node;
    if (node && streamRef.current && node.srcObject !== streamRef.current) {
      node.srcObject = streamRef.current;
    }
  }

  function openGallery() {
    if (cameraOnly) return;
    stopCamera();
    setError('');
    galleryInputRef.current?.click();
  }

  function stopCamera() {
    cameraRequestRef.current += 1;
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    setCameraReady(false);
    setMode('idle');
  }

  function cameraErrorMessage(cameraError) {
    if (!window.isSecureContext) {
      return 'Camera access requires a secure page. Open this app on localhost or use HTTPS.';
    }
    switch (cameraError?.name) {
      case 'NotAllowedError':
      case 'PermissionDeniedError':
        return 'Camera permission was denied. Allow camera access for this site in your browser settings, then try again.';
      case 'NotFoundError':
      case 'DevicesNotFoundError':
        return 'No camera was found on this device. Connect or enable a camera, then try again.';
      case 'NotReadableError':
      case 'TrackStartError':
        return 'The camera is busy or unavailable. Close other apps using it, then try again.';
      case 'OverconstrainedError':
        return 'The requested camera is unavailable. Try another camera on your device.';
      case 'SecurityError':
        return 'The browser blocked camera access. Check this site’s camera permission and try again.';
      default:
        return 'Could not start the camera. Check site permissions and make sure no other app is using it.';
    }
  }

  async function openCamera() {
    stopCamera();
    setError('');
    setMode('camera');

    if (!window.isSecureContext) {
      setError('Camera access requires a secure page. Open this app on localhost or use HTTPS.');
      setMode('idle');
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      setError('This browser does not provide camera access. Open the app in a current browser on localhost or HTTPS.');
      setMode('idle');
      return;
    }

    const requestId = ++cameraRequestRef.current;
    try {
      // Request directly from the button click so the browser can show its permission prompt.
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'user' },
        audio: false,
      });
      if (requestId !== cameraRequestRef.current) {
        stream.getTracks().forEach((track) => track.stop());
        return;
      }
      streamRef.current = stream;
      if (videoRef.current) videoRef.current.srcObject = stream;
    } catch (cameraError) {
      if (requestId === cameraRequestRef.current) {
        setError(cameraErrorMessage(cameraError));
        setMode('idle');
      }
    }
  }

  function onVideoReady() {
    setCameraReady(true);
  }

  function cancelCamera() {
    stopCamera();
  }

  function handleGalleryChange(event) {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file) return;
    const message = photoError(file);
    if (message) {
      setError(message);
      return;
    }
    setError('');
    onSelect(file);
  }

  function capturePhoto() {
    const video = videoRef.current;
    if (!video?.videoWidth || !video.videoHeight) return;
    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob((blob) => {
      if (!blob) {
        setError(cameraOnly
          ? 'Could not save that shot. Please try taking the photo again.'
          : 'Could not save that shot. Try again or choose from your gallery.');
        return;
      }
      const file = new File([blob], 'camera-capture.jpg', { type: 'image/jpeg' });
      setError('');
      onSelect(file);
      stopCamera();
    }, 'image/jpeg', 0.92);
  }

  function clearSelection() {
    setError('');
    onSelect(null);
  }

  const showingPreview = Boolean(previewUrl) && mode !== 'camera';
  const showingSaved = hasPhoto && !photoFile && mode !== 'camera';

  return (
    <section className="rounded-[1.75rem] border border-outline-variant/50 bg-surface-container-lowest p-4 sm:p-5 shadow-[0_8px_24px_rgba(29,23,50,0.06)]" aria-label={title}>
      <div className="flex items-start justify-between gap-3 mb-4">
        <div>
          <h2 className="font-subhead-lg text-subhead-lg text-on-surface">{title}</h2>
          <p className="font-body-md text-body-md text-on-surface-variant mt-1 leading-relaxed max-w-prose">
            {description}
          </p>
        </div>
        {(showingPreview || showingSaved) && (
          <span className="shrink-0 inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-tertiary-fixed text-on-tertiary-fixed font-label-sm text-label-sm">
            <span className="material-symbols-outlined text-[14px] material-symbols-filled">check</span>
            {photoFile ? 'New photo' : updateMode && hasPhoto ? 'Current photo' : 'Ready'}
          </span>
        )}
      </div>

      {mode === 'camera' ? (
        <div className="relative overflow-hidden rounded-2xl bg-inverse-surface h-64">
          <video
            ref={assignVideo}
            onLoadedMetadata={onVideoReady}
            autoPlay
            playsInline
            muted
            className="w-full h-full object-cover"
            aria-label={`${title} camera preview`}
          />
          <div className="absolute inset-x-0 bottom-0 p-3 flex items-center justify-between bg-gradient-to-t from-black/70 to-transparent">
            <button
              type="button"
              onClick={cancelCamera}
              className="h-10 px-3 rounded-full bg-white/15 text-white font-label-md text-label-md cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="button"
              onClick={capturePhoto}
              disabled={!cameraReady}
              aria-label="Take photo"
              className="w-14 h-14 rounded-full bg-white text-primary flex items-center justify-center shadow-lg disabled:opacity-50 cursor-pointer"
            >
              <span className="material-symbols-outlined text-[28px]">photo_camera</span>
            </button>
            {!cameraOnly && (
              <button
                type="button"
                onClick={openGallery}
                className="h-10 px-3 rounded-full bg-white/15 text-white font-label-md text-label-md cursor-pointer"
              >
                Gallery
              </button>
            )}
          </div>
        </div>
      ) : showingPreview ? (
        <div className="relative overflow-hidden rounded-2xl bg-surface-container h-64">
          <img src={previewUrl} alt={`${title} preview`} className="w-full h-full object-cover" />
        </div>
      ) : showingSaved && savedPhotoUrl ? (
        <div className="relative overflow-hidden rounded-2xl bg-surface-container h-52 sm:h-60">
          <img src={savedPhotoUrl} alt={`${title}, current photo`} className="w-full h-full object-cover" />
          <span className="absolute bottom-3 left-3 rounded-full bg-black/60 px-3 py-1.5 text-white font-label-sm text-label-sm backdrop-blur-sm">
            {savedText}
          </span>
        </div>
      ) : showingSaved ? (
        <div className="rounded-2xl bg-surface-container-low px-4 py-5 flex items-start gap-3">
          <span className="w-10 h-10 rounded-full bg-tertiary-fixed text-tertiary flex items-center justify-center shrink-0">
            <span className="material-symbols-outlined text-[21px] material-symbols-filled">lock</span>
          </span>
          <div>
            <p className="font-subhead-sm text-subhead-sm text-on-surface">Match photo is set</p>
            <p className="font-body-md text-body-md text-on-surface-variant mt-1 leading-relaxed">{savedText} Only your matches can see it.</p>
          </div>
        </div>
      ) : (
        <div className="rounded-2xl border border-dashed border-outline-variant bg-surface-container-low px-4 py-6 flex flex-col items-center text-center">
          <div className="w-14 h-14 rounded-full bg-primary-fixed text-primary flex items-center justify-center">
            <span className="material-symbols-outlined text-[30px]">add_a_photo</span>
          </div>
          <p className="font-subhead-sm text-subhead-sm text-on-surface mt-3">
            {cameraOnly ? 'Take a profile photo' : 'Add a photo'}
          </p>
          <p className="font-label-sm text-label-sm text-on-surface-variant mt-1">
            {cameraOnly ? 'Use your camera to capture this photo' : 'JPG, PNG, or WebP, up to 8 MB'}
          </p>
        </div>
      )}

      {mode !== 'camera' && (
        <div className={cameraOnly ? 'mt-3' : 'grid grid-cols-2 gap-2 mt-3'}>
          {!cameraOnly && (
            <button
              type="button"
              onClick={openGallery}
              className="h-11 rounded-full bg-primary text-on-primary font-label-md text-label-md flex items-center justify-center gap-1.5 cursor-pointer active:scale-[0.98] transition-transform"
            >
              <span className="material-symbols-outlined text-[18px]">photo_library</span>
              Choose photo
            </button>
          )}
          <button
            type="button"
            onClick={openCamera}
            className={`h-11 rounded-full ${cameraOnly ? 'w-full bg-primary text-on-primary' : 'bg-surface-container-high text-primary'} font-label-md text-label-md flex items-center justify-center gap-1.5 cursor-pointer active:scale-[0.98] transition-transform`}
          >
            <span className="material-symbols-outlined text-[18px]">photo_camera</span>
            {cameraOnly ? 'Take profile photo' : 'Take photo'}
          </button>
        </div>
      )}

      {showingPreview && (
        <button
          type="button"
          onClick={clearSelection}
          className="w-full mt-2 h-10 rounded-full text-primary font-label-md text-label-md cursor-pointer"
        >
          Remove this photo
        </button>
      )}

      {error && (
        <p role="alert" className="font-label-md text-label-md text-error text-center mt-2">
          {error}
        </p>
      )}

      {!cameraOnly && (
        <input
          ref={galleryInputRef}
          type="file"
          accept="image/jpeg,image/png,image/webp,.jpg,.jpeg,.png,.webp"
          onChange={handleGalleryChange}
          className="sr-only"
          tabIndex={-1}
          aria-hidden="true"
        />
      )}
    </section>
  );
}
