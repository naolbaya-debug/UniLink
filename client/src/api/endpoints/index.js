/**
 * Aggregate endpoint factory. Builds endpoint methods around the API client.
 */
import { createAuthEndpoints } from './auth.js';
import { createAdminEndpoints } from './admin.js';
import { createBrowseEndpoints } from './browse.js';
import { createLikesEndpoints } from './likes.js';
import { createMatchesEndpoints } from './matches.js';
import { createProfileEndpoints } from './profile.js';
import { createPhotoEndpoints } from './photo.js';
import { createSafetyEndpoints } from './safety.js';

export function createEndpoints(client) {
  return {
    admin: createAdminEndpoints(client),
    auth: createAuthEndpoints(client),
    profile: createProfileEndpoints(client),
    photo: createPhotoEndpoints(client),
    browse: createBrowseEndpoints(client),
    likes: createLikesEndpoints(client),
    matches: createMatchesEndpoints(client),
    safety: createSafetyEndpoints(client),
  };
}
