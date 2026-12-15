import { haptic } from '../../lib/telegram.js';

export function OnboardingStepOne({ nickname, setNickname, trimmedNickname, nicknameRef, gender, setGender, isStep1Valid, setStep, photoPicker }) {
  return (
      <div className="w-full max-w-[390px] min-h-screen flex flex-col relative bg-surface mx-auto">
        <div aria-hidden="true" className="w-full h-[56px] shrink-0 pointer-events-none pt-safe" />
        <main className="flex-1 flex flex-col relative w-full px-margin pb-safe bg-surface">
          <div className="flex flex-col w-full pb-28">
            {/* Top Progress Indicator */}
            <div className="flex flex-col w-full">
              <div className="flex items-center justify-between mb-2">
                <span className="font-label-sm text-label-sm uppercase tracking-wider text-on-surface-variant">
                  Step 1 of 3
                </span>
                <span className="inline-flex items-center gap-1 font-label-sm text-label-sm text-primary font-bold">
                  <span>✨ Profile Setup</span>
                </span>
              </div>
              <div className="grid grid-cols-3 gap-1.5 w-full h-1.5">
                <div className="h-full rounded-full bg-primary transition-all duration-300" />
                <div className="h-full rounded-full bg-surface-container-highest" />
                <div className="h-full rounded-full bg-surface-container-highest" />
              </div>
            </div>

            {/* Header */}
            <div className="mt-6 mb-6">
              <h1 className="font-headline-lg text-headline-lg text-on-surface tracking-tight flex items-center gap-2">
                <span>Let&apos;s set you up</span>
                <span className="text-2xl animate-bounce">👋</span>
              </h1>
              <p className="font-body-md text-body-md text-on-surface-variant mt-1.5 leading-relaxed">
                Pick a nickname. It&apos;s the only thing people see before you match.
              </p>
            </div>

            {photoPicker}

            {/* Form */}
            <form
              className="flex flex-col w-full space-y-6"
              onSubmit={(e) => {
                e.preventDefault();
                if (isStep1Valid) {
                  haptic('light');
                  setStep(2);
                }
              }}
            >
              {/* Nickname */}
              <div className="flex flex-col w-full">
                <div className="flex items-center justify-between mb-2">
                  <label
                    className="font-subhead-sm text-subhead-sm text-on-surface"
                    htmlFor="onboarding-nickname"
                  >
                    Nickname
                  </label>
                  <span className="font-label-sm text-label-sm text-tertiary font-bold flex items-center gap-1">
                    <span className="material-symbols-outlined text-[13px] material-symbols-filled">
                      verified_user
                    </span>
                    Campus Safe
                  </span>
                </div>

                <div className="relative w-full h-14 bg-surface-container-lowest rounded-2xl px-4 flex items-center justify-between shadow-sm focus-within:shadow-md focus-within:bg-surface-container-low transition-all duration-200">
                  <input
                    ref={nicknameRef}
                    id="onboarding-nickname"
                    type="text"
                    maxLength={30}
                    autoComplete="off"
                    placeholder="Choose a nickname"
                    value={nickname}
                    onChange={(e) => setNickname(e.target.value)}
                    className="w-full h-full bg-transparent font-subhead-lg text-subhead-lg text-on-surface placeholder:text-on-surface-variant/40 focus:outline-none pr-3"
                  />
                  <div className="flex items-center gap-2 shrink-0">
                    {nickname.length > 0 && (
                      <button
                        type="button"
                        aria-label="Clear text"
                        onClick={() => {
                          setNickname('');
                          nicknameRef.current?.focus();
                        }}
                        className="text-on-surface-variant/60 hover:text-on-surface transition-colors p-1 flex items-center justify-center cursor-pointer"
                      >
                        <span className="material-symbols-outlined text-[18px]">cancel</span>
                      </button>
                    )}
                    <span
                      className={`font-label-sm text-label-sm font-medium ${
                        trimmedNickname.length >= 2 ? 'text-on-surface-variant' : 'text-error'
                      }`}
                    >
                      {trimmedNickname.length}/30
                    </span>
                  </div>
                </div>

                <div className="flex items-center justify-between mt-1.5 px-1">
                  <span className="font-label-sm text-label-sm text-on-surface-variant">
                    2 to 30 characters
                  </span>
                  <span className="font-label-sm text-label-sm text-primary font-semibold">
                    Keep it cute &amp; friendly
                  </span>
                </div>
              </div>

              {/* Gender Cards */}
              <div className="flex flex-col w-full">
                <div className="flex items-center justify-between mb-2.5">
                  <label className="font-subhead-sm text-subhead-sm text-on-surface">I am</label>
                  <span className="font-label-sm text-label-sm text-on-surface-variant">
                    Used for smart pairing
                  </span>
                </div>

                <div className="grid grid-cols-2 gap-3 w-full">
                  {[
                    { value: 'male', label: 'Male', dorm: 'Dorm A & West', emoji: '🙋‍♂️' },
                    { value: 'female', label: 'Female', dorm: 'Dorm B & East', emoji: '🙋‍♀️' },
                  ].map((option) => {
                    const selected = gender === option.value;
                    return (
                      <button
                        key={option.value}
                        type="button"
                        onClick={() => {
                          haptic('light');
                          setGender(option.value);
                        }}
                        className={`relative p-5 rounded-3xl text-center flex flex-col items-center justify-center transition-all duration-200 group active:scale-[0.98] cursor-pointer ${
                          selected
                            ? 'bg-surface-container-high shadow-md'
                            : 'bg-surface-container-lowest shadow-sm hover:shadow'
                        }`}
                      >
                        <div
                          className={`w-16 h-16 rounded-full flex items-center justify-center mb-1 transition-transform group-hover:scale-105 ${
                            selected ? 'bg-surface-container-lowest shadow-sm' : 'bg-surface-container'
                          }`}
                        >
                          <span className="text-4xl select-none" role="img" aria-label={option.value}>
                            {option.emoji}
                          </span>
                        </div>
                        <span
                          className={`font-subhead-lg text-subhead-lg mt-2 ${
                            selected ? 'text-primary font-bold' : 'text-on-surface'
                          }`}
                        >
                          {option.label}
                        </span>
                        <span className="font-label-sm text-label-sm text-on-surface-variant mt-0.5">
                          {option.dorm}
                        </span>
                        {selected && (
                          <div className="absolute top-3.5 right-3.5 w-6 h-6 rounded-full bg-primary text-on-primary flex items-center justify-center shadow-sm">
                            <span className="material-symbols-outlined text-[15px] font-bold">check</span>
                          </div>
                        )}
                      </button>
                    );
                  })}
                </div>

                <div className="mt-3.5 p-3.5 rounded-2xl bg-surface-container flex items-center gap-3">
                  <div className="w-8 h-8 rounded-full bg-surface-container-highest flex items-center justify-center shrink-0 text-on-surface text-base">
                    <span>🔒</span>
                  </div>
                  <p className="font-body-md text-body-md text-on-surface text-xs leading-tight">
                    <strong className="font-semibold text-on-surface">Heads up:</strong> you
                    can&apos;t change this later for verified matching.
                  </p>
                </div>
              </div>
            </form>

            {/* Campus Vibe Pill Strip */}
            <div className="mt-6 p-4 rounded-2xl bg-surface-container-low flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="w-9 h-9 rounded-full bg-secondary-container text-on-secondary-container flex items-center justify-center text-sm font-bold">
                  <span>✨</span>
                </div>
                <div className="flex flex-col">
                  <span className="font-subhead-sm text-subhead-sm text-on-surface">
                    Campus Radius Active
                  </span>
                  <span className="font-label-sm text-label-sm text-on-surface-variant">
                    Connected with 1,420 students today
                  </span>
                </div>
              </div>
              <span className="material-symbols-outlined text-primary text-xl">bolt</span>
            </div>

            {/* Bottom Pinned Action Bar */}
            <div className="fixed bottom-0 left-0 right-0 max-w-[390px] mx-auto px-margin pb-6 pb-safe pt-3 bg-gradient-to-t from-surface via-surface/95 to-transparent pointer-events-auto z-40">
              <button
                type="button"
                disabled={!isStep1Valid}
                onClick={() => {
                  haptic('light');
                  setStep(2);
                }}
                className="w-full h-[52px] rounded-full bg-primary hover:bg-primary-container text-on-primary font-subhead-lg text-subhead-lg flex items-center justify-center gap-2 shadow-lg shadow-primary/25 active:scale-[0.98] transition-all disabled:opacity-60 disabled:cursor-not-allowed cursor-pointer"
              >
                <span>Continue</span>
                <span className="material-symbols-outlined text-lg">arrow_forward</span>
              </button>
              <p className="font-label-sm text-label-sm text-on-surface-variant text-center mt-2.5 flex items-center justify-center gap-1">
                <span className="material-symbols-outlined text-[13px] text-tertiary material-symbols-filled">
                  lock
                </span>
                <span>Your real name stays private until you match.</span>
              </p>
            </div>
          </div>
        </main>
      </div>
  );
}
