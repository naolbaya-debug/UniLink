import React, { useEffect, useRef, useState } from 'react';
import { OnboardingStepOne } from './onboarding/OnboardingStepOne.jsx';
import { OnboardingStepTwo } from './onboarding/OnboardingStepTwo.jsx';
import { OnboardingStepThree } from './onboarding/OnboardingStepThree.jsx';
import { PhotoPicker } from './onboarding/PhotoPicker.jsx';
import { haptic, useTelegramBackButton } from '../lib/telegram.js';

export function OnboardingWizard({ initialProfile, onComplete, profileApi }) {
  const [step, setStep] = useState(1);
  const [nickname, setNickname] = useState(initialProfile.nickname || '');
  const [gender, setGender] = useState(initialProfile.gender || '');
  const [realName, setRealName] = useState(initialProfile.realName || '');
  const [department, setDepartment] = useState(initialProfile.department || '');
  const [deptMenuOpen, setDeptMenuOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState('');
  const [photoFile, setPhotoFile] = useState(null);
  const [accountPhotoFile, setAccountPhotoFile] = useState(null);
  const [keywordCategories, setKeywordCategories] = useState([]);
  const [selectedKeywordIds, setSelectedKeywordIds] = useState(initialProfile.keywordIds || []);
  const [keywordsLoading, setKeywordsLoading] = useState(true);
  const [keywordsError, setKeywordsError] = useState('');

  const nicknameRef = useRef(null);

  const trimmedNickname = nickname.trim();
  const isStep1Valid = trimmedNickname.length >= 2 && trimmedNickname.length <= 30 && Boolean(gender);
  const trimmedRealName = realName.trim();
  const isStep2Valid = trimmedRealName.length >= 2 && Boolean(department);

  useEffect(() => {
    let active = true;
    profileApi.getKeywords()
      .then((data) => {
        if (active) {
          const categories = data.categories || [];
          setKeywordCategories(categories);
          if (!categories.length) setKeywordsError('No interests are available yet. Seed the keyword list in the backend, then reload.');
        }
      })
      .catch(() => {
        if (active) setKeywordsError('Could not load interests. Check the connection and try again.');
      })
      .finally(() => {
        if (active) setKeywordsLoading(false);
      });
    return () => { active = false; };
  }, [profileApi]);

  useTelegramBackButton(step > 1, () => {
    haptic('light');
    setStep((prev) => Math.max(1, prev - 1));
  });

  const handleFinish = async () => {
    if (saving) return;
    haptic('success');
    setSaving(true);
    setSaveError('');
    try {
      await onComplete({
        ...initialProfile,
        nickname: trimmedNickname,
        gender,
        realName: trimmedRealName,
        department,
        photoFile,
        accountPhotoFile,
        keywordIds: selectedKeywordIds,
      });
    } catch (error) {
      setSaveError(error.message || 'Could not save your profile. Please try again.');
    } finally {
      setSaving(false);
    }
  };

  const hasPhoto = Boolean(initialProfile.hasPhoto);
  const hasAccountPhoto = Boolean(initialProfile.hasAccountPhoto);
  const onSelectPhoto = (file) => {
    setPhotoFile(file);
    setSaveError('');
  };
  const onSelectAccountPhoto = (file) => {
    setAccountPhotoFile(file);
    setSaveError('');
  };
  const toggleKeyword = (id) => {
    setSelectedKeywordIds((current) => {
      if (current.includes(id)) return current.filter((item) => item !== id);
      if (current.length >= 10) return current;
      return [...current, id];
    });
    setSaveError('');
  };
  const profilePhotoPicker = (
    <PhotoPicker
      title="Profile photo"
      description="Shown on your profile. Capture it now with your camera."
      savedText="Your profile photo is already saved. Pick a new one only if you want to replace it."
      hasPhoto={hasPhoto}
      photoFile={photoFile}
      onSelect={onSelectPhoto}
      cameraOnly
    />
  );
  const accountPhotoPicker = (
    <PhotoPicker
      title="Photo matches will see"
      description="Only someone you match with can see this. Upload a photo from your gallery or take one with your camera."
      savedText="Your match photo is already saved. Pick a new one only if you want to replace it."
      hasPhoto={hasAccountPhoto}
      photoFile={accountPhotoFile}
      onSelect={onSelectAccountPhoto}
    />
  );

  if (step === 1) return <OnboardingStepOne
    nickname={nickname} setNickname={setNickname} trimmedNickname={trimmedNickname}
    nicknameRef={nicknameRef} gender={gender} setGender={setGender}
    isStep1Valid={isStep1Valid} setStep={setStep}
    photoPicker={<div className="mb-6">{profilePhotoPicker}</div>}
  />;

  if (step === 2) return <OnboardingStepTwo
    realName={realName} setRealName={setRealName} trimmedRealName={trimmedRealName}
    department={department} setDepartment={setDepartment} deptMenuOpen={deptMenuOpen}
    setDeptMenuOpen={setDeptMenuOpen} isStep2Valid={isStep2Valid} setStep={setStep}
  />;

  return <OnboardingStepThree
    nickname={nickname} trimmedNickname={trimmedNickname} gender={gender}
    trimmedRealName={trimmedRealName} department={department} saving={saving}
    saveError={saveError} handleFinish={handleFinish} setStep={setStep}
    hasPhoto={hasPhoto} photoFile={photoFile}
    photoPicker={(
      <div className="mt-5 flex flex-col gap-3">
        <div>
          <h2 className="font-subhead-lg text-subhead-lg text-on-surface">Your photos</h2>
          <p className="font-body-md text-body-md text-on-surface-variant mt-1">
            Capture your profile photo with the camera, then choose a match photo from your gallery or take one.
          </p>
        </div>
        {profilePhotoPicker}
        {accountPhotoPicker}
        <section className="rounded-3xl bg-surface-container-lowest p-4 shadow-sm" aria-label="Choose your interests">
          <div className="mb-3">
            <h2 className="font-subhead-lg text-subhead-lg text-on-surface">Your interests</h2>
            <p className="font-body-md text-body-md text-on-surface-variant mt-1">
              Choose 5 to 10 interests so we can find people you may connect with. {selectedKeywordIds.length}/10 selected.
            </p>
          </div>
          {keywordsLoading && <p className="font-label-md text-label-md text-on-surface-variant">Loading interests…</p>}
          {keywordsError && <p role="alert" className="font-label-md text-label-md text-error">{keywordsError}</p>}
          {!keywordsLoading && !keywordsError && keywordCategories.map((group) => (
            <div key={group.category} className="mb-4 last:mb-0">
              <h3 className="font-label-md text-label-md text-on-surface-variant mb-2">{group.category}</h3>
              <div className="flex flex-wrap gap-2">
                {group.keywords.map((keyword) => {
                  const selected = selectedKeywordIds.includes(keyword.id);
                  return (
                    <button
                      key={keyword.id}
                      type="button"
                      aria-pressed={selected}
                      onClick={() => toggleKeyword(keyword.id)}
                      disabled={!selected && selectedKeywordIds.length >= 10}
                      className={`rounded-full px-3 py-2 font-label-md text-label-md transition-colors ${selected ? 'bg-primary text-on-primary' : 'bg-surface-container text-on-surface'} disabled:opacity-50`}
                    >
                      {keyword.name}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </section>
      </div>
    )}
    keywordCount={selectedKeywordIds.length}
    keywordsLoading={keywordsLoading}
    keywordsError={keywordsError}
    hasAccountPhoto={hasAccountPhoto} accountPhotoFile={accountPhotoFile}
  />;
}
