import React, { useState } from 'react';

export function SplashScreen({ onLogin, onDevelopmentLogin, developmentLoginAvailable = false }) {
  const [devAccount, setDevAccount] = useState('new_student');
  const [devLoginError, setDevLoginError] = useState('');
  const [isSigningIn, setIsSigningIn] = useState(false);

  const handleDevelopmentLogin = async () => {
    if (isSigningIn) return;c
    setIsSigningIn(true);
    setDevLoginError('');
    try {
      await onDevelopmentLogin(devAccount);
    } catch (error) {
      setDevLoginError(error.message || 'Could not sign in. Check that the API is running.');
    } finally {
      setIsSigningIn(false);
    }
  };

  return (
    <div className="bg-gradient-to-b from-[#E9E3FF] to-[#FCE7F3] dark:from-[#221a3b] dark:to-[#2e1b33] text-on-surface min-h-screen w-full flex flex-col justify-between items-center relative overflow-hidden antialiased select-none">
      {/* Ambient glowing backdrop blurs */}
      <div className="absolute -top-16 -left-16 w-64 h-64 bg-[#8B7CF6]/15 rounded-full blur-3xl pointer-events-none" />
      <div className="absolute -bottom-16 -right-16 w-72 h-72 bg-[#F9A8D4]/25 rounded-full blur-3xl pointer-events-none" />

      {/* Top Telegram Safe Area (56px) */}
      <div className="w-full h-14 shrink-0 pointer-events-none pt-safe" aria-hidden="true" />

      {/* Center Content: Logo, Wordmark & Tagline */}
      <main className="w-full flex-1 flex flex-col items-center justify-center px-8 text-center -mt-6">
        <div className="relative group animate-float-icon">
          <div className="absolute inset-0 bg-[#8B7CF6]/30 rounded-[28px] blur-xl transform translate-y-3" />
          <div className="relative w-[88px] h-[88px] rounded-[24px] bg-[#8B7CF6] flex items-center justify-center shadow-lg shadow-[#8B7CF6]/25 border border-white/40">
            <svg
              className="w-14 h-14"
              viewBox="0 0 56 56"
              fill="none"
              xmlns="http://www.w3.org/2000/svg"
              aria-hidden="true"
            >
              <path
                d="M22 17C16.477 17 12 21.477 12 27C12 34.5 20.5 41 26 43.5C26.5 43.7 27 43.8 27.5 43.8"
                stroke="white"
                strokeWidth="3.2"
                strokeLinecap="round"
              />
              <path
                d="M22 17C24.8 17 27.3 18.8 28 21.5C28.7 18.8 31.2 17 34 17C39.523 17 44 21.477 44 27C44 34.5 35.5 41 30 43.5"
                stroke="white"
                strokeWidth="3.2"
                strokeLinecap="round"
              />
              <path
                d="M24 27.5C24 24.5 26.5 22.8 28 24.5C29.5 22.8 32 24.5 32 27.5C32 31.5 28 34.5 28 34.5C28 34.5 24 31.5 24 27.5Z"
                fill="white"
              />
              <path
                d="M17 39L13.5 43.5L19.5 42"
                stroke="white"
                strokeWidth="2.5"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
              <path
                d="M39 39L42.5 43.5L36.5 42"
                stroke="white"
                strokeWidth="2.5"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
          </div>
        </div>

        <div className="mt-7 flex flex-col items-center">
          <h1 className="text-[36px] font-black tracking-tight text-on-surface leading-none">
            Unilink
          </h1>
          <p className="mt-3.5 text-[16px] font-semibold text-on-surface-variant flex items-center justify-center gap-1.5 leading-snug">
            <span>Meet people from your campus</span>
            <span className="inline-block">💜</span>
          </p>
        </div>
      </main>

      {/* Bottom Area: Animated Loading Dots & Telegram Sign-In Text */}
      <footer className="w-full shrink-0 flex flex-col items-center pb-12 pb-safe pt-4 px-6 z-10">
        <div className="flex items-center gap-2 mb-3.5" aria-label="Loading">
          <div className="w-2.5 h-2.5 rounded-full bg-[#8B7CF6] animate-bounce-dot-1" />
          <div className="w-2.5 h-2.5 rounded-full bg-[#8B7CF6] animate-bounce-dot-2" />
          <div className="w-2.5 h-2.5 rounded-full bg-[#8B7CF6] animate-bounce-dot-3" />
        </div>
        <p className="text-[13px] font-semibold tracking-wide text-on-surface-variant flex items-center justify-center gap-1.5">
          <span>{developmentLoginAvailable ? 'Development sign-in' : 'Sign in with Telegram'}</span>
        </p>
        {!developmentLoginAvailable && onLogin && (
          <button
            type="button"
            onClick={onLogin}
            className="mt-6 w-full max-w-[280px] h-[52px] rounded-full bg-primary text-on-primary font-subhead-lg text-subhead-lg flex items-center justify-center gap-2 shadow-lg shadow-primary/25 active:scale-[0.98] transition-all cursor-pointer"
          >
            <span>Continue with Telegram</span>
            <span className="material-symbols-outlined text-lg leading-none">arrow_forward</span>
          </button>
        )}
        {developmentLoginAvailable && (
          <div className="mt-6 w-full max-w-[280px] flex flex-col gap-3 text-left">
            <label htmlFor="development-account" className="text-sm font-semibold text-on-surface">
              Choose a test account
            </label>
            <select
              id="development-account"
              value={devAccount}
              onChange={(event) => setDevAccount(event.target.value)}
              className="h-12 rounded-xl bg-surface-container-lowest px-4 text-on-surface shadow-sm"
            >
              <option value="new_student">New student · test onboarding</option>
              <option value="student_male">Dev Alex · male profile</option>
              <option value="student_female">Dev Sam · female profile</option>
              <option value="student_male_2">Jordan · male profile</option>
              <option value="student_male_3">Noah · male profile</option>
              <option value="student_male_4">Eli · male profile</option>
              <option value="student_male_5">Mika · male profile</option>
              <option value="student_female_2">Maya · female profile</option>
              <option value="student_female_3">Nia · female profile</option>
              <option value="student_female_4">Zoe · female profile</option>
              <option value="student_female_5">Hana · female profile</option>
              <option value="admin">Campus Admin · moderation tools</option>
            </select>
            <button
              type="button"
              disabled={isSigningIn}
              onClick={handleDevelopmentLogin}
              className="w-full h-[52px] rounded-full bg-primary text-on-primary font-subhead-lg text-subhead-lg disabled:opacity-70"
            >
              {isSigningIn ? 'Signing in…' : 'Sign in and test UniLink'}
            </button>
            {devLoginError && (
              <p role="alert" className="text-sm text-error">{devLoginError}</p>
            )}
            <p className="text-xs leading-relaxed text-on-surface-variant">
              Uses the local API and database. This option is available only in development.
            </p>
          </div>
        )}
        <div className="h-2 w-full" />
      </footer>
    </div>
  );
}
