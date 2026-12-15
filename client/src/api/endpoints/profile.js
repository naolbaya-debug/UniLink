/**
 * Profile endpoints
 * GET /me
 * POST /profile
 */

export function createProfileEndpoints(client) {
  return {
    async getMe() {
      return client.get('/me');
    },

    async getKeywords() {
      return client.get('/keywords');
    },

    async saveKeywords(keywordIds) {
      return client.post('/profile/keywords', { keyword_ids: keywordIds });
    },

    /**
     * Update profile fields. Any of nickname, real_name, department, gender.
     * Gender can only be set once; later changes are ignored by the server.
     */
    async updateProfile({ nickname, real_name, department, gender }) {
      const body = {};
      if (nickname !== undefined) body.nickname = nickname;
      if (real_name !== undefined) body.real_name = real_name;
      if (department !== undefined) body.department = department;
      if (gender !== undefined) body.gender = gender;
      return client.post('/profile', body);
    },
  };
}
