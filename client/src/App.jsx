import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useAppData } from './app/hooks/useAppData.js';
import { toProfile } from './app/data/mappers.js';
import { useToast } from './app/providers/toast-provider.jsx';
import { MatchCelebration } from './components/features/MatchCelebration.jsx';
import { AdminScreen } from './screens/AdminScreen.jsx';
import { TabBar } from './components/TabBar.jsx';
import { Toast } from './components/ui/Toast.jsx';
import { SessionProvider, useSession } from './app/providers/session-provider.jsx';
import { TelegramProvider } from './app/providers/telegram-provider.jsx';
import { ToastProvider } from './app/providers/toast-provider.jsx';
import { getMatchContactState } from './data/uiOptions.js';
import { DiscoverScreen } from './screens/DiscoverScreen.jsx';
import { EditDetailsScreen } from './screens/EditDetailsScreen.jsx';
import { MatchDetailScreen } from './screens/MatchDetailScreen.jsx';
import { MatchesScreen } from './screens/MatchesScreen.jsx';
import { LikesScreen } from './screens/LikesScreen.jsx';
import { OnboardingWizard } from './screens/OnboardingWizard.jsx';
import { ProfileScreen } from './screens/ProfileScreen.jsx';
import { SplashScreen } from './screens/SplashScreen.jsx';
import {
  AccountDisabledState,
  OfflineState,
  OpenInTelegramState,
  SessionExpiredState,
} from './screens/SystemStates.jsx';

// Internal page component that wraps session + telegram + toast providers.
function AppShell() {
  const { token, login, loginDevelopment, logout, updateUser, api } = useSession();

  // --- Route state ---
  const [route, setRoute] = useState('splash');

  const [activeTab, setActiveTab] = useState('discover');
  const [selectedMatchId, setSelectedMatchId] = useState(null);
  const [editFocusField, setEditFocusField] = useState(null);

  // --- Data state (from API) ---
  const [profile, setProfile] = useState(null);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const { toast, show: showToast } = useToast();
  const [isOffline, setIsOffline] = useState(
    typeof navigator !== 'undefined' ? !navigator.onLine : false
  );
  // --- Network detection ---
  useEffect(() => {
    const handleOnline = () => setIsOffline(false);
    const handleOffline = () => setIsOffline(true);
    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);
    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, []);

  const handleAuthError = useCallback((err) => {
    if (err?.status === 401) {
      logout();
      setRoute('expired');
      return;
    }
    if (err?.status === 403) {
      logout();
      setRoute('disabled');
      return;
    }
    showToast(err?.message || 'Could not connect to UniLink', 'error');
  }, [logout, showToast]);

  const [celebrationMatch, setCelebrationMatch] = useState(null);
  const appData = useAppData({
    api,
    onError: handleAuthError,
    onToast: showToast,
    onMatch: setCelebrationMatch,
  });
  const {
    candidates, matches, receivedLikes, isLoadingLikes, likingUserId,
    loadCandidates, loadMatches, loadReceivedLikes,
    handleLikeCandidate, handleLikeBack, openMatchDetail, shareContact, removeMatch,
  } = appData;

  useEffect(() => {
    if (!token) return undefined;
    let active = true;
    const loadAccount = async () => {
      try {
        const me = await api.profile.getMe();
        if (!active) return;
        setProfile((previous) => toProfile(me, previous || {}));
        updateUser(me);
        if (me.profile_complete) {
          setRoute('main');
          const results = await Promise.allSettled([
            loadCandidates(),
            loadMatches(),
            loadReceivedLikes(),
          ]);
          if (active && results.some((result) => result.status === 'rejected')) {
            const failure = results.find((result) => result.status === 'rejected');
            handleAuthError(failure.reason);
          }
        } else {
          setRoute('onboarding');
        }
      } catch (err) {
        if (active) handleAuthError(err);
      }
    };
    loadAccount();
    return () => { active = false; };
  }, [token, api, updateUser, loadCandidates, loadMatches, loadReceivedLikes, handleAuthError]);

  useEffect(() => {
    if (!token || route !== 'main') return undefined;
    const intervalId = setInterval(() => {
      loadReceivedLikes().catch(handleAuthError);
    }, 30_000);
    return () => clearInterval(intervalId);
  }, [token, route, loadReceivedLikes, handleAuthError]);

  // --- Login handler (Telegram initData) ---
  const handleTelegramLogin = useCallback(async () => {
    const tg = window.Telegram?.WebApp;
    const initData = tg?.initData || '';
    if (!initData) {
      setRoute('not_in_telegram');
      return;
    }
    const result = await login(initData);
    if (result.ok) {
      setProfile((previous) => toProfile(result.user, previous || {}));
      setRoute(result.user.profile_complete ? 'main' : 'onboarding');
    } else {
      if (result.state === 'account_disabled') setRoute('disabled');
      else if (result.state === 'network') setRoute('offline');
      else setRoute('expired');
    }
  }, [login]);

  const handleDevelopmentLogin = useCallback(async (account) => {
    const result = await loginDevelopment(account);
    if (!result.ok) {
      if (result.state === 'network') setRoute('offline');
      throw new Error(result.message || 'Development sign-in is unavailable.');
    }
    setProfile((previous) => toProfile(result.user, previous || {}));
    setRoute(result.user.profile_complete ? 'main' : 'onboarding');
  }, [loginDevelopment]);


  // Local contact-state helper for derived UI state.
  const hasMatchNotification = useMemo(
    () =>
      matches.some((m) => {
        const s = getMatchContactState(m);
        return s === 'new' || s === 'your_turn';
      }),
    [matches]
  );

  const selectedMatch = useMemo(
    () => matches.find((m) => m.id === selectedMatchId) || null,
    [matches, selectedMatchId]
  );

  const handleRefreshDiscover = useCallback(async () => {
    if (isRefreshing) return;
    setIsRefreshing(true);
    try {
      await loadCandidates();
      showToast('Fresh campus peers loaded', 'auto_awesome');
    } catch (err) {
      handleAuthError(err);
    } finally {
      setIsRefreshing(false);
    }
  }, [loadCandidates, isRefreshing, showToast, handleAuthError]);

  const handleOpenMatchDetail = useCallback((matchId) => {
    setSelectedMatchId(matchId);
    setRoute('match_detail');
    openMatchDetail(matchId);
  }, [openMatchDetail]);

  const handleRemoveMatch = useCallback(async (matchId, action, reason) => {
    const removed = await removeMatch(matchId, action, reason);
    if (!removed) return;
    setSelectedMatchId(null);
    setRoute('main');
    setActiveTab('matches');
  }, [removeMatch]);

  const handleProfilePhotoUpdate = useCallback(
    async ({ profilePhotoFile, accountPhotoFile }) => {
      for (const [purpose, file] of [
        ['profile', profilePhotoFile],
        ['account', accountPhotoFile],
      ]) {
        if (!file) continue;
        try {
          const signed = await api.photo.getUploadSignature(purpose);
          const requiredUploadFields = [
            'api_key', 'timestamp', 'signature', 'folder', 'type', 'allowed_formats',
          ];
          if (!signed.upload_url || requiredUploadFields.some((field) => signed[field] == null)) {
            throw new Error('Photo uploads are not configured. Check the backend Cloudinary settings.');
          }
          const form = new FormData();
          for (const field of requiredUploadFields) {
            form.append(field, String(signed[field]));
          }
          form.append('file', file);
          let uploadResponse;
          try {
            uploadResponse = await fetch(signed.upload_url, { method: 'POST', body: form });
          } catch {
            throw new Error('Could not reach photo storage. Check your connection and try again.');
          }
          const uploadResult = await uploadResponse.json().catch(() => null);
          if (!uploadResponse.ok || !uploadResult?.public_id) {
            throw new Error(uploadResult?.error?.message || 'Photo upload failed. Check the selected image and try again.');
          }
          try {
            await api.photo.confirmUpload(uploadResult.public_id, purpose);
          } catch {
            throw new Error('The photo uploaded but could not be confirmed. Please retry setup; the server must confirm it before your profile is active.');
          }
        } catch (err) {
          handleAuthError(err);
          throw err;
        }
      }

      // Re-read completion state after photo confirmation before updating local profile.
      let completedProfile;
      try {
        completedProfile = await api.profile.getMe();
      } catch (err) {
        handleAuthError(err);
        throw err;
      }
      const nextProfile = toProfile(completedProfile, profile);
      setProfile(nextProfile);
      updateUser(completedProfile);
      showToast('Photos updated');
    },
    [api, handleAuthError, profile, showToast, toProfile, updateUser]
  );

  // System states take precedence if active
  if (isOffline || route === 'offline') {
    return (
      <div className="w-full max-w-[390px] mx-auto min-h-screen bg-surface">
        <OfflineState
          onRetry={() => {
            const currentlyOnline =
              typeof navigator === 'undefined' ? true : navigator.onLine;
            setIsOffline(!currentlyOnline);
            if (currentlyOnline && route === 'offline') {
              if (!token) {
                setRoute('splash');
              } else {
                setRoute('main');
                Promise.allSettled([
                  loadCandidates(),
                  loadMatches(),
                  loadReceivedLikes(),
                ]).then((results) => {
                  const failure = results.find((result) => result.status === 'rejected');
                  if (failure) handleAuthError(failure.reason);
                });
              }
            }
          }}
        />
      </div>
    );
  }

  if (route === 'not_in_telegram') {
    return (
      <div className="w-full max-w-[390px] mx-auto min-h-screen bg-surface">
        <OpenInTelegramState />
      </div>
    );
  }

  if (route === 'expired') {
    return (
      <div className="w-full max-w-[390px] mx-auto min-h-screen bg-surface">
        <SessionExpiredState onReconnect={handleTelegramLogin} />
      </div>
    );
  }

  if (route === 'disabled') {
    return (
      <div className="w-full max-w-[390px] mx-auto min-h-screen bg-surface">
        <AccountDisabledState />
      </div>
    );
  }

  if (route === 'admin') {
    return (
      <div className="w-full max-w-[390px] mx-auto min-h-screen bg-surface relative">
        <Toast toast={toast} />
        <AdminScreen
          api={api.admin}
          onBack={() => {
            setRoute('main');
            setActiveTab('profile');
          }}
          onUnauthorized={handleAuthError}
          onToast={showToast}
        />
      </div>
    );
  }

  if (route === 'splash') {
    const hasTelegramInitData = typeof window !== 'undefined'
      && Boolean(window.Telegram?.WebApp?.initData);
    return (
      <div className="w-full max-w-[390px] mx-auto min-h-screen bg-surface">
        <SplashScreen
          onLogin={handleTelegramLogin}
          onDevelopmentLogin={handleDevelopmentLogin}
          developmentLoginAvailable={import.meta.env.DEV && !hasTelegramInitData}
        />
      </div>
    );
  }

  if (route === 'onboarding') {
    return (
      <OnboardingWizard
        initialProfile={profile || {
          nickname: '',
          gender: '',
          realName: '',
          department: '',
          classYear: '',
          emoji: '✨',
          telegramUsername: '',
          hasPublicUsername: false,
        }}
        onComplete={async (updatedProfile) => {
          let saved;
          try {
            saved = await api.profile.updateProfile({
              nickname: updatedProfile.nickname,
              gender: updatedProfile.gender,
              real_name: updatedProfile.realName,
              department: updatedProfile.department,
            });
          } catch (err) {
            handleAuthError(err);
            throw err;
          }

          for (const [purpose, file] of [
            ['profile', updatedProfile.photoFile],
            ['account', updatedProfile.accountPhotoFile],
          ]) {
            if (!file) continue;
            try {
              const signed = await api.photo.getUploadSignature(purpose);
              const requiredUploadFields = [
                'api_key', 'timestamp', 'signature', 'folder', 'type', 'allowed_formats',
              ];
              if (!signed.upload_url || requiredUploadFields.some((field) => signed[field] == null)) {
                throw new Error('Photo uploads are not configured. Check the backend Cloudinary settings.');
              }
              const form = new FormData();
              for (const field of requiredUploadFields) {
                form.append(field, String(signed[field]));
              }
              form.append('file', file);
              let uploadResponse;
              try {
                uploadResponse = await fetch(signed.upload_url, { method: 'POST', body: form });
              } catch {
                throw new Error('Could not reach photo storage. Check your connection and try again.');
              }
              const uploadResult = await uploadResponse.json().catch(() => null);
              if (!uploadResponse.ok || !uploadResult?.public_id) {
                throw new Error(uploadResult?.error?.message || 'Photo upload failed. Check the selected image and try again.');
              }
              try {
                await api.photo.confirmUpload(uploadResult.public_id, purpose);
              } catch {
                throw new Error('The photo uploaded but could not be confirmed. Please retry setup; the server must confirm it before your profile is active.');
              }
            } catch (err) {
              handleAuthError(err);
              throw err;
            }
          }

          // Re-read completion state after photo confirmation before entering Discover.
          let completedProfile;
          try {
            completedProfile = await api.profile.getMe();
          } catch (err) {
            handleAuthError(err);
            throw err;
          }
          if (!completedProfile.profile_complete) {
            throw new Error('Your profile is still incomplete. Add a photo and try again.');
          }
          const nextProfile = toProfile(completedProfile, updatedProfile);
          setProfile(nextProfile);
          updateUser(completedProfile);
          setRoute('main');
          setActiveTab('discover');
          const results = await Promise.allSettled([
            loadCandidates(),
            loadMatches(),
            loadReceivedLikes(),
          ]);
          const failure = results.find((result) => result.status === 'rejected');
          if (failure) handleAuthError(failure.reason);
        }}
      />
    );
  }

  if (route === 'match_detail' && selectedMatch) {
    return (
      <div className="w-full max-w-[390px] mx-auto min-h-screen bg-surface relative">
        <Toast toast={toast} />
        <MatchDetailScreen
          match={selectedMatch}
          onBack={() => {
            setSelectedMatchId(null);
            setRoute('main');
            setActiveTab('matches');
          }}
          onShareContact={shareContact}
          onUnmatch={(id) => handleRemoveMatch(id, 'unmatch')}
          onBlock={(id) => handleRemoveMatch(id, 'block')}
          onReport={(id, reason) => handleRemoveMatch(id, 'report', reason)}
          onShowToast={showToast}
        />
      </div>
    );
  }

  if (route === 'edit_details') {
    return (
      <div className="w-full max-w-[390px] mx-auto min-h-screen bg-surface relative">
        <Toast toast={toast} />
        <EditDetailsScreen
          profile={profile}
          focusField={editFocusField}
          onSave={async (updated) => {
            let saved;
            try {
              saved = await api.profile.updateProfile({
                nickname: updated.nickname,
                real_name: updated.realName,
                department: updated.department,
              });
            } catch (err) {
              handleAuthError(err);
              throw err;
            }
            const nextProfile = toProfile(saved, updated);
            setProfile(nextProfile);
            updateUser(saved);
            setEditFocusField(null);
            setRoute('main');
            setActiveTab('profile');
            showToast('Profile updated');
          }}
          onCancel={() => {
            setEditFocusField(null);
            setRoute('main');
            setActiveTab('profile');
          }}
          onPhotosSave={handleProfilePhotoUpdate}
        />
      </div>
    );
  }

  // Main navigation shell (Discover, Likes, Matches, Profile)
  return (
    <div className="w-full max-w-[390px] mx-auto min-h-screen bg-surface flex flex-col relative">
      <Toast toast={toast} />

      {/* Top 56px Telegram Header Reservation */}
      <header className="fixed top-0 inset-x-0 z-40 h-14 bg-surface/80 backdrop-blur-xl pt-safe pointer-events-none max-w-[390px] mx-auto">
        <div className="h-14 w-full" />
      </header>

      <main className="flex flex-col flex-1 w-full pt-14 pb-[88px] px-margin bg-surface min-h-screen">
        {activeTab === 'discover' && (
          <DiscoverScreen
            candidates={candidates}
            isRefreshing={isRefreshing}
            onLikeCandidate={handleLikeCandidate}
            onRefresh={handleRefreshDiscover}
          />
        )}

        {activeTab === 'likes' && (
          <LikesScreen
            likes={receivedLikes}
            isLoading={isLoadingLikes}
            likingUserId={likingUserId}
            onLikeBack={handleLikeBack}
            onRefresh={() => loadReceivedLikes().catch(handleAuthError)}
          />
        )}

        {activeTab === 'matches' && (
          <MatchesScreen
            matches={matches}
            onSelectMatch={handleOpenMatchDetail}
            onGoToDiscover={() => setActiveTab('discover')}
          />
        )}

        {activeTab === 'profile' && (
          <ProfileScreen
            profile={profile}
            onOpenAdmin={() => setRoute('admin')}
            onEditDetails={(field = null) => {
              setEditFocusField(field);
              setRoute('edit_details');
            }}
            onChangeEmoji={(emoji) => setProfile((prev) => ({ ...prev, emoji }))}
            onShowToast={showToast}
          />
        )}
      </main>

      <TabBar
        activeTab={activeTab}
        onSelectTab={(tab) => {
          setActiveTab(tab);
          setRoute('main');
          if (tab === 'likes') loadReceivedLikes().catch(handleAuthError);
        }}
        hasMatchNotification={hasMatchNotification}
        receivedLikeCount={receivedLikes.length}
      />

      {/* Match Celebration Fullscreen Overlay */}
      <MatchCelebration
        match={celebrationMatch}
        userNickname={profile?.nickname}
        onSeeProfile={(matchId) => {
          setCelebrationMatch(null);
          handleOpenMatchDetail(matchId);
        }}
        onKeepBrowsing={() => setCelebrationMatch(null)}
      />
    </div>
  );
}

export default function App() {
  return (
    <SessionProvider>
      <TelegramProvider>
        <ToastProvider>
          <AppShell />
        </ToastProvider>
      </TelegramProvider>
    </SessionProvider>
  );
}
