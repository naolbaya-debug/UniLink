export function OnboardingStepThree({
  nickname, trimmedNickname, gender, trimmedRealName, department, saving,
  saveError, handleFinish, setStep, hasPhoto, photoFile, photoPicker,
  hasAccountPhoto, accountPhotoFile, keywordCount, keywordsLoading, keywordsError,
}) {
  const profileReady = hasPhoto || Boolean(photoFile);
  const accountReady = hasAccountPhoto || Boolean(accountPhotoFile);
  const photosReady = profileReady && accountReady;
  const photoReady = photosReady && keywordCount >= 5;
  const finishLabel = saving
    ? 'Saving profile…'
    : keywordsLoading
      ? 'Loading interests…'
      : keywordsError
        ? 'Interests unavailable'
        : photoReady
      ? 'Start discovering'
      : !profileReady && !accountReady
        ? 'Add both photos first'
        : !profileReady
          ? 'Add your profile photo'
          : !accountReady
            ? 'Add the match photo'
            : keywordCount < 5
              ? `Choose ${5 - keywordCount} more interests`
              : 'Start discovering';
  return (
    <div className="w-full max-w-[390px] min-h-screen flex flex-col relative bg-surface mx-auto">
      <div aria-hidden="true" className="w-full h-[56px] shrink-0 pointer-events-none pt-safe" />
      <main className="flex-1 flex flex-col relative w-full px-margin pb-safe bg-surface">
        <div className="flex flex-col w-full relative pb-10">
          {/* Decorative Ambient Confetti & Sparkles */}
          <div className="absolute -top-3 left-1 pointer-events-none select-none flex gap-2 items-center opacity-85">
            <span className="inline-block w-2.5 h-2.5 rounded-full bg-secondary-fixed-dim transform rotate-12" />
            <span className="inline-block w-1.5 h-1.5 rounded-full bg-primary transform -rotate-45" />
            <span className="inline-block w-2 h-2 rounded-full bg-tertiary-fixed-dim" />
            <span className="text-secondary font-headline-sm leading-none ml-1">✨</span>
          </div>
          <div className="absolute -top-4 right-2 pointer-events-none select-none flex gap-2 items-center opacity-85">
            <span className="text-primary font-headline-sm leading-none mr-0.5">✨</span>
            <span className="inline-block w-2 h-2 rounded-full bg-primary-container" />
            <span className="inline-block w-2.5 h-2.5 rounded-full bg-secondary-fixed transform rotate-45" />
            <span className="inline-block w-1.5 h-1.5 rounded-full bg-tertiary-fixed" />
          </div>

          {/* Stepper Top Bar */}
          <div className="flex flex-col gap-2.5 w-full pt-1">
            <div className="flex items-center justify-between">
              <span className="font-label-md text-label-md text-on-surface-variant font-medium">
                Step 3 of 3
              </span>
              <div className="flex items-center gap-1.5 px-3 py-1 bg-surface-container rounded-full shadow-sm">
                <span className="font-label-sm text-label-sm text-primary font-bold">
                  Profile Setup
                </span>
                <span className="text-xs">✨</span>
              </div>
            </div>
            <div className="grid grid-cols-3 gap-2 w-full mt-0.5">
              <div className="h-2 rounded-full bg-primary" />
              <div className="h-2 rounded-full bg-primary" />
              <div className="h-2 rounded-full bg-primary" />
            </div>
          </div>

          {/* Header */}
          <div className="flex flex-col gap-1 mt-5">
            <div className="flex items-center gap-2">
              <h1 className="font-headline-lg text-headline-lg text-on-surface tracking-tight">
                You&apos;re almost in
              </h1>
              <span className="text-2xl animate-bounce" style={{ animationDuration: '2s' }}>
                🎉
              </span>
            </div>
            <p className="font-body-md text-body-md text-on-surface-variant leading-relaxed">
              Here&apos;s how your info is shared, step by step.
            </p>
          </div>

          {photoPicker}

          {/* Privacy Reveal Ladder Card */}
          <div className="flex flex-col mt-5 p-5 bg-surface-container-lowest rounded-lg shadow-xl shadow-primary/10 relative overflow-hidden">
            <div className="absolute -top-12 -right-12 w-28 h-28 bg-surface-container rounded-full blur-2xl pointer-events-none" />
            <div className="flex items-center gap-2 mb-4">
              <div className="w-6 h-6 rounded-full bg-surface-container flex items-center justify-center text-primary">
                <span className="material-symbols-outlined text-sm leading-none material-symbols-filled">
                  shield
                </span>
              </div>
              <span className="font-subhead-sm text-subhead-sm text-on-surface font-bold tracking-tight">
                Privacy by default
              </span>
            </div>

            <div className="relative flex flex-col gap-5 pl-1">
              <div className="absolute left-[19px] top-6 bottom-6 w-0.5 border-l-2 border-dotted border-primary-fixed-dim pointer-events-none" />

              <div className="flex items-start gap-3.5 relative z-10">
                <div className="w-10 h-10 shrink-0 rounded-full bg-surface-container flex items-center justify-center shadow-sm">
                  <span className="text-base select-none">🌱</span>
                </div>
                <div className="flex flex-col pt-0.5">
                  <span className="font-subhead-lg text-subhead-lg text-on-surface font-bold">
                    Browsing
                  </span>
                  <span className="font-body-md text-body-md text-on-surface-variant">
                    People see only your nickname.
                  </span>
                </div>
              </div>

              <div className="flex items-start gap-3.5 relative z-10">
                <div className="w-10 h-10 shrink-0 rounded-full bg-secondary-fixed flex items-center justify-center shadow-sm">
                  <span className="text-base select-none">💜</span>
                </div>
                <div className="flex flex-col pt-0.5">
                  <span className="font-subhead-lg text-subhead-lg text-on-surface font-bold">
                    You match
                  </span>
                  <span className="font-body-md text-body-md text-on-surface-variant">
                    They see your real name and department.
                  </span>
                </div>
              </div>

              <div className="flex items-start gap-3.5 relative z-10">
                <div className="w-10 h-10 shrink-0 rounded-full bg-tertiary-fixed flex items-center justify-center shadow-sm">
                  <span className="text-base select-none">🔓</span>
                </div>
                <div className="flex flex-col pt-0.5">
                  <span className="font-subhead-lg text-subhead-lg text-on-surface font-bold">
                    You both share contact
                  </span>
                  <span className="font-body-md text-body-md text-on-surface-variant">
                    They see your Telegram @username.
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Profile Summary Card */}
          <div className="flex flex-col mt-4 p-5 bg-surface-container-lowest rounded-lg shadow-xl shadow-primary/10">
            <div className="flex items-center justify-between pb-3">
              <h2 className="font-subhead-lg text-subhead-lg text-on-surface font-bold">
                Your profile summary
              </h2>
              <span className="font-label-sm text-label-sm text-tertiary bg-tertiary-fixed/40 px-2 py-0.5 rounded-full font-bold">
                Verified
              </span>
            </div>

            <div className="flex flex-col gap-1.5">
              <div className="flex items-center justify-between py-2 px-3 rounded-full bg-surface-container-low">
                <span className="font-body-md text-body-md text-on-surface-variant">Nickname</span>
                <div className="flex items-center gap-3 min-w-0">
                  <span className="font-subhead-sm text-subhead-sm text-on-surface font-bold truncate">
                    {trimmedNickname}
                  </span>
                  <button
                    type="button"
                    onClick={() => setStep(1)}
                    className="font-subhead-sm text-subhead-sm text-primary hover:text-on-primary-fixed-variant font-bold cursor-pointer"
                  >
                    Edit
                  </button>
                </div>
              </div>

              <div className="flex items-center justify-between py-2 px-3 rounded-full bg-surface-container-low">
                <span className="font-body-md text-body-md text-on-surface-variant">Gender</span>
                <div className="flex items-center gap-3">
                  <div className="flex items-center gap-1">
                    <span className="font-subhead-sm text-subhead-sm text-on-surface font-bold">
                      {gender === 'male' ? 'Male' : 'Female'}
                    </span>
                    <span className="material-symbols-outlined text-[13px] text-on-surface-variant material-symbols-filled">
                      lock
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => setStep(1)}
                    className="font-subhead-sm text-subhead-sm text-primary hover:text-on-primary-fixed-variant font-bold cursor-pointer"
                  >
                    Edit
                  </button>
                </div>
              </div>

              <div className="flex items-center justify-between py-2 px-3 rounded-full bg-surface-container-low">
                <span className="font-body-md text-body-md text-on-surface-variant">Name</span>
                <div className="flex items-center gap-3 min-w-0">
                  <span className="font-subhead-sm text-subhead-sm text-on-surface font-bold truncate">
                    {trimmedRealName}
                  </span>
                  <button
                    type="button"
                    onClick={() => setStep(2)}
                    className="font-subhead-sm text-subhead-sm text-primary hover:text-on-primary-fixed-variant font-bold cursor-pointer"
                  >
                    Edit
                  </button>
                </div>
              </div>

              <div className="flex items-center justify-between py-2 px-3 rounded-full bg-surface-container-low">
                <span className="font-body-md text-body-md text-on-surface-variant">Department</span>
                <div className="flex items-center gap-3 min-w-0">
                  <span className="font-subhead-sm text-subhead-sm text-on-surface font-bold truncate">
                    {department}
                  </span>
                  <button
                    type="button"
                    onClick={() => setStep(2)}
                    className="font-subhead-sm text-subhead-sm text-primary hover:text-on-primary-fixed-variant font-bold cursor-pointer"
                  >
                    Edit
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* Bottom CTA */}
          <div className="flex flex-col items-center gap-2.5 mt-6 mb-2">
            <button
              type="button"
              disabled={saving || !photoReady || keywordsLoading || Boolean(keywordsError)}
              onClick={() => {
                if (!photoReady) return;
                handleFinish();
              }}
              className="w-full h-[52px] rounded-full bg-primary text-on-primary font-subhead-lg text-subhead-lg font-bold flex items-center justify-center gap-2 shadow-lg shadow-primary/25 active:scale-[0.98] transition-transform duration-150 cursor-pointer"
            >
              <span>{finishLabel}</span>
              <span className="material-symbols-outlined text-lg leading-none">arrow_forward</span>
            </button>
            {saveError && (
              <p role="alert" className="font-label-md text-label-md text-error text-center">
                {saveError}
              </p>
            )}
            <div className="flex items-center gap-1.5 px-2">
              <span className="material-symbols-outlined text-xs text-on-surface-variant material-symbols-filled">
                tune
              </span>
              <p className="font-label-sm text-label-sm text-on-surface-variant text-center">
                You can adjust your privacy settings anytime in Profile.
              </p>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
