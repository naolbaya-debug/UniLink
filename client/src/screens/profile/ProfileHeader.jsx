import { haptic } from '../../lib/telegram.js';

export function ProfileHeader({ profile, onOpenAvatar }) {
  const setSheet = onOpenAvatar;
  return (
<section className="flex flex-col items-center text-center pt-2">
        <div
          className="relative group cursor-pointer"
          onClick={() => {
            haptic('light');
            setSheet('avatar');
          }}
        >
          <div className="w-24 h-24 rounded-full bg-gradient-to-tr from-secondary-fixed via-primary-fixed to-surface-container flex items-center justify-center shadow-[0_8px_24px_rgba(139,124,246,0.22)] select-none transition-transform active:scale-95 duration-200 overflow-hidden">
            {profile.profilePhotoUrl && <img src={profile.profilePhotoUrl} alt="Your profile picture" className="w-full h-full object-cover" />}
            {!profile.profilePhotoUrl &&
            <span aria-label={profile.nickname} className="text-4xl filter drop-shadow-sm select-none" role="img">
              {profile.emoji || '🥭'}
            </span>}
          </div>
          <button
            type="button"
            aria-label="Change avatar"
            onClick={(e) => {
              e.stopPropagation();
              haptic('light');
              setSheet('avatar');
            }}
            className="absolute bottom-0 right-0 w-8 h-8 rounded-full bg-primary text-on-primary flex items-center justify-center shadow-md shadow-primary/30 transition-transform active:scale-90 cursor-pointer"
          >
            <span className="material-symbols-outlined text-[18px]">photo_camera</span>
          </button>
        </div>

        <div className="mt-space-md flex flex-col items-center">
          <div className="flex items-center gap-space-xs">
            <h1 className="font-headline-lg text-headline-lg text-on-surface">
              {profile.nickname}
            </h1>
            <span className="inline-flex items-center px-2 py-0.5 rounded-full bg-tertiary-fixed text-on-tertiary-fixed font-label-sm text-label-sm">
              <span className="material-symbols-outlined text-[12px] mr-0.5 material-symbols-filled">
                verified
              </span>
              Verified
            </span>
          </div>
          <p className="font-subhead-sm text-subhead-sm text-on-surface-variant flex items-center gap-1 mt-0.5">
            <span>{profile.department}</span>
            <span className="inline-block w-1 h-1 rounded-full bg-outline-variant" />
            <span>{profile.classYear || "Class of '26"}</span>
          </p>
        </div>
      </section>
  );
}
