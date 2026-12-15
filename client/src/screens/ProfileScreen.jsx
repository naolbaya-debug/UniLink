import React, { useState } from 'react';
import { ProfileActions } from './profile/ProfileActions.jsx';
import { ProfileDetailsCard } from './profile/ProfileDetailsCard.jsx';
import { ProfileHeader } from './profile/ProfileHeader.jsx';
import { PrivacyGuide } from './profile/PrivacyGuide.jsx';
import { ProfileSheets } from './profile/ProfileSheets.jsx';

export function ProfileScreen({
  profile, onEditDetails, onChangeEmoji, onShowToast, onOpenAdmin,
}) {
  const [sheet, setSheet] = useState(null); // 'avatar' | 'safety' | 'help'

  return (
    <div className="flex flex-col w-full pb-6 space-y-space-lg">
      <ProfileHeader profile={profile} onOpenAvatar={() => setSheet('avatar')} />

      <ProfileDetailsCard profile={profile} onEditDetails={onEditDetails} />

      <PrivacyGuide />

      <ProfileActions onOpenSheet={setSheet} />

      {profile?.isAdmin && (
        <button
          type="button"
          onClick={onOpenAdmin}
          className="w-full flex items-center justify-between rounded-lg bg-surface-container-lowest p-4 text-left shadow-[0_8px_24px_rgba(139,124,246,0.08)] transition-colors hover:bg-surface-container-low"
        >
          <span className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-full bg-primary-fixed text-primary">
              <span className="material-symbols-outlined">admin_panel_settings</span>
            </span>
            <span className="flex flex-col">
              <span className="font-subhead-lg text-subhead-lg text-on-surface">Admin tools</span>
              <span className="font-label-md text-label-md text-on-surface-variant">
                Review reports and moderate accounts
              </span>
            </span>
          </span>
          <span className="material-symbols-outlined text-outline-variant">chevron_right</span>
        </button>
      )}

      <div className="text-center pt-1">
        <p className="font-label-sm text-label-sm text-outline">
          Unilink Campus Network • Version 2.4.0
        </p>
      </div>

      <ProfileSheets
        profile={profile}
        sheet={sheet}
        setSheet={setSheet}
        onChangeEmoji={onChangeEmoji}
        onShowToast={onShowToast}
      />
    </div>
  );
}
