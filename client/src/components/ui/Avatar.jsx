import React from 'react';

const SIZE_MAP = {
  sm: 'w-12 h-12 text-xl',
  md: 'w-[52px] h-[52px] text-2xl',
  lg: 'w-20 h-20 text-4xl',
  xl: 'w-24 h-24 text-[44px]',
};

export function Avatar({
  emoji = '✨',
  gradient = 'from-primary-fixed to-secondary-fixed',
  size = 'sm',
  online = false,
  unread = false,
  verified = false,
  label,
  imageUrl = null,
  className = '',
}) {
  const sizeClass = SIZE_MAP[size] || SIZE_MAP.sm;

  return (
    <div
      className={`relative rounded-full flex items-center justify-center flex-shrink-0 bg-gradient-to-tr ${gradient} shadow-sm select-none ${sizeClass} ${className}`}
      aria-label={label}
    >
      {imageUrl ? (
        <img
          src={imageUrl}
          alt={label || 'Profile photo'}
          className="absolute inset-0 h-full w-full rounded-full object-cover"
        />
      ) : (
        <span className="leading-none select-none">{emoji}</span>
      )}
      {online && (
        <span className="absolute bottom-0 right-0 w-3 h-3 bg-[#7DD3B0] rounded-full border-2 border-surface-container-lowest" />
      )}
      {unread && (
        <span className="absolute top-0 right-0 w-3 h-3 bg-primary rounded-full ring-2 ring-surface-container-lowest shadow-sm" />
      )}
      {verified && (
        <span className="absolute bottom-1 right-1 w-5 h-5 rounded-full bg-tertiary-container text-on-tertiary flex items-center justify-center shadow-sm">
          <span className="material-symbols-outlined text-[12px] material-symbols-filled">
            verified
          </span>
        </span>
      )}
    </div>
  );
}
