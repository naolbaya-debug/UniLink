/** Authenticated photo upload endpoints. */
export function createPhotoEndpoints(client) {
  return {
    async getUploadSignature(purpose) {
      return client.post('/photo/upload-signature', { purpose });
    },

    async confirmUpload(publicId, purpose) {
      return client.post('/photo/confirm', { public_id: publicId, purpose });
    },
  };
}
