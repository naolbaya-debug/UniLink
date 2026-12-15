export function toProfile(me, previous = {}) {
  return {
    ...previous,
    nickname: me.nickname || '',
    gender: me.gender || '',
    realName: me.real_name || '',
    department: me.department || '',
    classYear: previous.classYear || '',
    emoji: previous.emoji || '✨',
    telegramUsername: me.telegram_username || '',
    hasPublicUsername: Boolean(me.telegram_username),
    isAdmin: Boolean(me.is_admin),
    hasPhoto: Boolean(me.has_photo),
    hasAccountPhoto: Boolean(me.has_account_photo),
    profilePhotoUrl: me.profile_photo_url || null,
    accountPhotoUrl: me.account_photo_url || null,
    keywordIds: me.keyword_ids || previous.keywordIds || [],
  };
}

export function toMatch(row) {
  const timestamp = row.matched_at ? Date.parse(row.matched_at) : 0;
  return {
    id: row.match_id,
    otherUserId: row.other_user.id,
    nickname: row.other_user.nickname,
    emoji: '✨',
    avatarGradient: 'from-primary-fixed to-secondary-fixed',
    matchedTimestamp: Number.isNaN(timestamp) ? 0 : timestamp,
    matchedLabel: 'Matched recently',
    unread: false,
    myContactShared: row.i_shared_contact,
    theirContactShared: row.they_shared_contact,
    hasPublicUsername: false,
  };
}

export function toCandidate(candidate) {
  return {
    id: candidate.id,
    nickname: candidate.nickname,
    emoji: '✨',
    avatarGradient: 'from-primary-fixed to-secondary-fixed',
    subtitle: candidate.created_at ? 'Joined recently' : '',
    isNew: false,
    online: false,
    liked: false,
  };
}

export function toReceivedLike(person) {
  return { id: person.id, nickname: person.nickname, likedAt: person.liked_at };
}
