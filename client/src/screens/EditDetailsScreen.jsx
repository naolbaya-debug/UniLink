import React, { useEffect, useRef, useState } from 'react';
import { haptic, useTelegramBackButton } from '../lib/telegram.js';
import { EditDetailsForm } from './edit-details/EditDetailsForm.jsx';
import { PhotoPicker } from './onboarding/PhotoPicker.jsx';

export function EditDetailsScreen({ profile, focusField, onSave, onCancel, onPhotosSave }) {
  const [nickname, setNickname] = useState(profile.nickname);
  const [realName, setRealName] = useState(profile.realName);
  const [department, setDepartment] = useState(profile.department);
  const [profilePhotoFile, setProfilePhotoFile] = useState(null);
  const [accountPhotoFile, setAccountPhotoFile] = useState(null);
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState('');

  const nicknameRef = useRef(null);
  const realNameRef = useRef(null);
  const deptRef = useRef(null);

  useTelegramBackButton(true, onCancel);

  useEffect(() => {
    if (focusField === 'nickname') nicknameRef.current?.focus();
    else if (focusField === 'realName') realNameRef.current?.focus();
    else if (focusField === 'department') deptRef.current?.focus();
  }, [focusField]);

  const trimmedNick = nickname.trim();
  const trimmedName = realName.trim();
  const isValid = trimmedNick.length >= 2 && trimmedNick.length <= 30 && trimmedName.length >= 2;
  const isDirty =
    trimmedNick !== profile.nickname ||
    trimmedName !== profile.realName ||
    department !== profile.department ||
    Boolean(profilePhotoFile) ||
    Boolean(accountPhotoFile);

  const canSave = isValid && isDirty && !saving;

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!canSave) return;
    haptic('success');
    setSaving(true);
    setSaveError('');
    try {
      // Save text profile fields first (if any changed)
      if (trimmedNick !== profile.nickname || trimmedName !== profile.realName || department !== profile.department) {
        await onSave({
          ...profile,
          nickname: trimmedNick,
          realName: trimmedName,
          department,
        });
      }
      // Save photos if any selected (old photos auto-deleted by backend)
      if (profilePhotoFile || accountPhotoFile) {
        await onPhotosSave({ profilePhotoFile, accountPhotoFile });
      }
    } catch (error) {
      setSaveError(error.message || 'Could not save your changes. Please try again.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col relative bg-surface pt-safe pb-safe">
      <div className="flex flex-col w-full max-w-2xl mx-auto px-margin pb-space-xl">
        {/* Top Navigation Header */}
        <header className="flex flex-col gap-space-xs pt-space-xs pb-space-md">
          <div className="flex items-center justify-between mb-space-xs">
            <button
              type="button"
              aria-label="Go back"
              onClick={() => {
                haptic('light');
                onCancel();
              }}
              className="w-10 h-10 -ml-2 rounded-full flex items-center justify-center text-on-surface-variant active:bg-surface-container transition-colors cursor-pointer"
            >
              <span className="material-symbols-outlined text-[24px]">arrow_back_ios_new</span>
            </button>
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-surface-container-high text-primary font-label-md text-label-md shadow-sm">
              <span className="w-2 h-2 rounded-full bg-tertiary-container animate-pulse" />
              Campus Verified
            </span>
          </div>
          <div>
            <h1 className="font-headline-lg text-headline-lg text-on-surface tracking-tight">
              Edit your details
            </h1>
            <p className="font-body-md text-body-md text-on-surface-variant mt-0.5">
              Update your campus display information.
            </p>
          </div>
        </header>

        {/* Photo pickers */}
        <section className="w-full mb-space-lg" aria-labelledby="edit-photos-title">
          <div className="flex items-start gap-3 mb-4">
            <div className="w-10 h-10 rounded-2xl bg-primary-fixed text-primary flex items-center justify-center shrink-0">
              <span className="material-symbols-outlined">photo_library</span>
            </div>
            <div className="pt-0.5">
              <h2 id="edit-photos-title" className="font-subhead-lg text-subhead-lg text-on-surface">Your photos</h2>
              <p className="font-body-md text-body-md text-on-surface-variant mt-1">
                Choose a photo for your campus profile and a separate one for your matches.
              </p>
            </div>
          </div>
          <div className="flex flex-col gap-4">
            <PhotoPicker
              title="Profile photo"
              description="Shown on your profile and while browsing."
              savedText="Profile photo saved."
              hasPhoto={Boolean(profile.profilePhotoUrl)}
              savedPhotoUrl={profile.profilePhotoUrl}
              photoFile={profilePhotoFile}
              onSelect={setProfilePhotoFile}
              cameraOnly
              updateMode
            />
            <PhotoPicker
              title="Match photo"
              description="Only seen by people you match with."
              savedText="Match photo saved."
              hasPhoto={Boolean(profile.hasAccountPhoto)}
              savedPhotoUrl={profile.accountPhotoUrl}
              photoFile={accountPhotoFile}
              onSelect={setAccountPhotoFile}
              updateMode
            />
          </div>
          <p className="font-label-md text-label-md text-on-surface-variant mt-3 px-1">
            JPG, PNG, or WebP · up to 8 MB
          </p>
        </section>

        <EditDetailsForm
          profile={profile}
          nickname={nickname}
          setNickname={setNickname}
          trimmedNick={trimmedNick}
          realName={realName}
          setRealName={setRealName}
          department={department}
          setDepartment={setDepartment}
          nicknameRef={nicknameRef}
          realNameRef={realNameRef}
          deptRef={deptRef}
          saveError={saveError}
          handleSubmit={handleSubmit}
          canSave={canSave}
          saving={saving}
          onCancel={onCancel}
        />
      </div>
    </div>
  );
}
