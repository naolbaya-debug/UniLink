import { useCallback, useState } from 'react';
import { toCandidate, toMatch, toReceivedLike } from '../data/mappers.js';

const DEFAULT_AVATAR = 'from-primary-fixed to-secondary-fixed';

/** Owns API-backed feature data and mutations used by the main app shell. */
export function useAppData({ api, onError, onToast, onMatch }) {
  const [candidates, setCandidates] = useState([]);
  const [matches, setMatches] = useState([]);
  const [receivedLikes, setReceivedLikes] = useState([]);
  const [isLoadingLikes, setIsLoadingLikes] = useState(false);
  const [likingUserId, setLikingUserId] = useState(null);

  const loadCandidates = useCallback(async () => {
    const rows = await api.browse.getBrowse();
    const next = rows.map(toCandidate);
    setCandidates(next);
    return next;
  }, [api]);

  const loadMatches = useCallback(async () => {
    const rows = await api.matches.getMatches();
    const next = rows.map(toMatch);
    setMatches(next);
    return next;
  }, [api]);

  const loadReceivedLikes = useCallback(async () => {
    setIsLoadingLikes(true);
    try {
      const rows = await api.likes.getReceivedLikes();
      const next = rows.map(toReceivedLike);
      setReceivedLikes(next);
      return next;
    } finally {
      setIsLoadingLikes(false);
    }
  }, [api]);

  const handleLikeCandidate = useCallback(async (candidate) => {
    setCandidates((previous) => previous.map((item) =>
      item.id === candidate.id ? { ...item, liked: true } : item
    ));
    try {
      const result = await api.likes.likeUser(candidate.id);
      if (result.matched) {
        const match = {
          id: result.match_id,
          otherUserId: candidate.id,
          nickname: candidate.nickname,
          emoji: candidate.emoji,
          avatarGradient: candidate.avatarGradient,
          matchedTimestamp: Date.now(),
          matchedLabel: 'Matched recently',
          unread: true,
          myContactShared: false,
          theirContactShared: false,
          hasPublicUsername: false,
        };
        setMatches((previous) => [match, ...previous.filter((item) => item.id !== result.match_id)]);
        onMatch(match);
        loadMatches().catch(onError);
        loadReceivedLikes().catch(onError);
      }
      return result;
    } catch (error) {
      setCandidates((previous) => previous.map((item) =>
        item.id === candidate.id ? { ...item, liked: false } : item
      ));
      onError(error);
      return null;
    }
  }, [api, loadMatches, loadReceivedLikes, onError, onMatch]);

  const handleLikeBack = useCallback(async (person) => {
    setLikingUserId(person.id);
    try {
      const result = await handleLikeCandidate({
        ...person,
        emoji: '✨',
        avatarGradient: DEFAULT_AVATAR,
      });
      if (result) await loadReceivedLikes();
    } catch (error) {
      onError(error);
    } finally {
      setLikingUserId(null);
    }
  }, [handleLikeCandidate, loadReceivedLikes, onError]);

  const openMatchDetail = useCallback(async (matchId) => {
    setMatches((previous) => previous.map((match) =>
      match.id === matchId ? { ...match, unread: false, photoUrl: null } : match
    ));
    try {
      const data = await api.matches.getMatchProfile(matchId);
      setMatches((previous) => previous.map((match) => match.id === matchId ? {
        ...match,
        gender: data.gender,
        realName: data.real_name,
        department: data.department,
        photoUrl: data.photo_url || null,
        myContactShared: data.i_shared_contact,
        telegramUsername: data.telegram_username || '',
        hasPublicUsername: Boolean(data.telegram_username) || !data.contact_unavailable,
      } : match));
    } catch (error) {
      onError(error);
    }
  }, [api, onError]);

  const shareContact = useCallback(async (matchId) => {
    try {
      const match = matches.find((item) => item.id === matchId);
      const result = await api.matches.shareContact(matchId);
      const contact = result.they_shared_contact
        ? await api.matches.getMatchProfile(matchId)
        : {};
      setMatches((previous) => previous.map((item) => item.id === matchId ? {
        ...item,
        myContactShared: true,
        theirContactShared: result.they_shared_contact,
        telegramUsername: contact.telegram_username || '',
        hasPublicUsername: !contact.contact_unavailable,
        realName: contact.real_name || item.realName,
        department: contact.department || item.department,
      } : item));
      onToast(
        result.they_shared_contact
          ? `Contact unlocked with ${match?.nickname || 'your match'}!`
          : `Shared! Waiting for ${match?.nickname || 'your match'}`,
        result.they_shared_contact ? 'lock_open' : 'schedule',
      );
    } catch (error) {
      onError(error);
    }
  }, [api, matches, onError, onToast]);

  const removeMatch = useCallback(async (matchId, action, reason) => {
    const match = matches.find((item) => item.id === matchId);
    if (!match) return false;
    try {
      if (action === 'unmatch') await api.safety.unmatch(matchId);
      else if (action === 'block') await api.safety.blockUser(match.otherUserId);
      else if (action === 'report') await api.safety.reportUser(match.otherUserId, reason);
    } catch (error) {
      onError(error);
      return false;
    }
    setMatches((previous) => previous.filter((item) => item.id !== matchId));
    const messages = {
      unmatch: ['Match removed', 'heart_broken'],
      block: ['User blocked', 'block'],
      report: ['Report sent safely', 'verified_user'],
    };
    const [message, icon] = messages[action] || messages.unmatch;
    onToast(message, icon);
    return true;
  }, [api, matches, onError, onToast]);

  return {
    candidates, matches, receivedLikes, isLoadingLikes, likingUserId,
    loadCandidates, loadMatches, loadReceivedLikes,
    handleLikeCandidate, handleLikeBack, openMatchDetail, shareContact, removeMatch,
  };
}
